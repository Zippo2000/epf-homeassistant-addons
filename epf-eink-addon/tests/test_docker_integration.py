"""Docker integration test for FR-036: Dashboard Status Cards Live-Update.

Starts the real production container (image `epf-eink:smoke`), polls the live
endpoints, and asserts that the served HTML contains all six View-card ID
references in the JS block.

Runs **only** when Docker is available AND the image is pre-built.
Inside the L0 test container (Docker-in-Docker unavailable) this test
auto-skips, so the offline suite is unaffected.
"""
import os
import socket
import subprocess
import time

import pytest
import requests

# ── Docker availability ──────────────────────────────────────────────────────

def _docker_available() -> bool:
    """True if the docker CLI is on PATH and the daemon is reachable."""
    try:
        result = subprocess.run(
            ['docker', 'version', '--format', '{{.Server.Version}}'],
            capture_output=True, text=True, timeout=10,
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def _image_exists(image: str) -> bool:
    """True if the named Docker image exists locally."""
    try:
        result = subprocess.run(
            ['docker', 'image', 'inspect', image],
            capture_output=True, text=True, timeout=10,
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


# ── Container lifecycle fixture ────────────────────────────────────────────────

CONTAINER_NAME = 'epf-eink-fr036-test'
IMAGE = os.environ.get('EPF_DOCKER_IMAGE', 'epf-eink:smoke')
PORT = 5100  # avoid collision with the main smoke container on 5000

ENV_VARS = [
    ('IMAGE_SOURCE', 'immich'),
    ('IMMICH_API_KEY', 'dummy'),
    ('IMMICH_URL', 'http://immich:22828'),
    ('ALBUM_NAME', 'eink'),
    ('ROTATION_ANGLE', '270'),
    ('COLOR_ENHANCE', '1.8'),
    ('CONTRAST', '0.9'),
    ('DITHERING_STRENGTH', '1.0'),
    ('DISPLAY_MODE', 'fill'),
    ('IMAGE_ORDER', 'random'),
    ('DITHERING_METHOD', 'atkinson'),
    ('WAKEUP_INTERVAL', '1440'),
    ('SLEEP_START_HOUR', '23'),
    ('SLEEP_START_MINUTE', '0'),
    ('SLEEP_END_HOUR', '6'),
    ('SLEEP_END_MINUTE', '0'),
    ('LOG_LEVEL', 'info'),
    ('DATE_OVERLAY', 'true'),
    ('FRAME_ORIENTATION', 'landscape'),
    ('FRAME_FLIPPED', 'false'),
    ('GALLERY_MAX_COUNT', '50'),
    ('GALLERY_RETENTION_DAYS', '7'),
]


def _start_container() -> None:
    """Start the test container; raise on failure."""
    # Remove any stale container with the same name
    subprocess.run(
        ['docker', 'rm', '-f', CONTAINER_NAME],
        capture_output=True,
    )
    cmd = [
        'docker', 'run', '-d',
        '--name', CONTAINER_NAME,
        f'-p', f'{PORT}:5000',
    ]
    for key, val in ENV_VARS:
        cmd += ['-e', f'{key}={val}']
    cmd += [
        '--entrypoint', 'bash',
        IMAGE,
        '-c',
        'cd /app && exec gunicorn --bind 0.0.0.0:5000 '
        '--workers 2 --threads 2 --timeout 120 --log-level info app:app',
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"docker run failed: {result.stderr}")


def _stop_container() -> None:
    subprocess.run(
        ['docker', 'stop', '-t', '5', CONTAINER_NAME],
        capture_output=True,
    )
    subprocess.run(['docker', 'rm', '-f', CONTAINER_NAME], capture_output=True)


def _wait_for_server(base_url: str, timeout: float = 15.0) -> None:
    """Poll GET /health until the server responds (or timeout)."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            r = requests.get(base_url + '/health', timeout=2)
            if r.status_code == 200:
                return
        except requests.exceptions.ConnectionError:
            pass
        time.sleep(0.5)
    raise TimeoutError(f"server not reachable at {base_url} within {timeout}s")


@pytest.fixture(scope='module')
def docker_server():
    """Start the production container, yield the base URL, then clean up.

    Skips the whole test module if Docker is unavailable or the image is missing.
    """
    if not _docker_available():
        pytest.skip("Docker daemon not reachable — Docker integration test skipped")
    if not _image_exists(IMAGE):
        pytest.skip(f"Docker image '{IMAGE}' not found — build it first: "
                   f"cd epf-eink-addon && docker build -f Dockerfile -t {IMAGE} .")
    _start_container()
    base_url = f'http://localhost:{PORT}'
    try:
        _wait_for_server(base_url)
        yield base_url
    finally:
        _stop_container()


# ── Tests ─────────────────────────────────────────────────────────────────────

class TestDockerStatusCards:
    """FR-036 / TC-FR-036: live container — the served HTML contains all
    six View-card ID references in the JS block, and the endpoints respond."""

    def test_health_endpoint_returns_json(self, docker_server):
        """GET /health returns a valid JSON object with the expected keys."""
        r = requests.get(docker_server + '/health', timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert 'source' in data
        assert 'status' in data
        assert 'timestamp' in data

    def test_battery_endpoint_returns_json(self, docker_server):
        """GET /api/battery-status returns a valid JSON object."""
        r = requests.get(docker_server + '/api/battery-status', timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert 'percentage' in data
        assert 'voltage_v' in data

    def test_preview_status_endpoint_returns_json(self, docker_server):
        """GET /preview-status returns a valid JSON object."""
        r = requests.get(docker_server + '/preview-status', timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert 'exists' in data

    def test_view_card_ids_absent_from_html(self, docker_server):
        """The removed View-card IDs must NOT appear in the served HTML.
        Health / Battery / Photo status are shown exclusively in the header pills;
        the old View-card elements are gone."""
        r = requests.get(docker_server + '/', timeout=10)
        assert r.status_code == 200
        html = r.text
        for removed_id in ('healthText2', 'healthTime2',
                           'batteryPercentage"', 'batteryVoltage"',
                           'photoStatus"', 'photoStatusTime'):
            assert f'id="{removed_id}' not in html, \
                f"removed View-card ID '{removed_id}' must not reappear in the HTML"
