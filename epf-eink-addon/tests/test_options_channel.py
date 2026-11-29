# -*- coding: utf-8 -*-
"""TC-FR-037 / TC-IFR-004 — Configuration channel separation (2.8.0, FR-037).

The manifest (`config.yaml`) defines **only** the connection / secrets / source options
(the 19 fields of IFR-004). The 17 display/behaviour settings are owned by the settings
page (runtime YAML) and are **not** add-on options any more. These tests are the
regression guard for that boundary: they fail if a display option re-enters the manifest
or if the `options:`/`schema:` key sets drift apart.

Case 4 additionally proves that removing a field from the schema does **not** change the
env/seed path: a legacy value (as a field in `options.json` would deliver it) still
seeds `DEFAULT_CONFIG` on the first start.
"""

import os
import sys
from unittest.mock import MagicMock, patch

import pytest
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST_PATH = os.path.join(HERE, '..', 'config.yaml')

# The 20 options the manifest SHALL offer (FR-037 clause 1; IFR-004).
KEPT_OPTIONS = (
    'image_source',
    'immich_api_key', 'immich_url', 'album_name',
    'ha_api_token', 'ha_url',
    'comfyui_prompt', 'comfyui_negative_prompt',
    'comfyui_width', 'comfyui_height', 'comfyui_seed',
    'comfyui_max_generations', 'comfyui_entity_id', 'comfyui_direct_url',
    'comfyui_workflow_json', 'comfyui_checkpoint',
    'comfyui_workflows', 'comfyui_active_workflow',
    'log_level',
    'data_dir',
)

# The exact schema types of the kept options (IFR-004).
KEPT_SCHEMAS = {
    'image_source': 'list(immich|comfyui_ha|comfyui_direct)',
    'immich_api_key': 'str',
    'immich_url': 'str',
    'album_name': 'str',
    'ha_api_token': 'str',
    'ha_url': 'str?',
    'comfyui_prompt': 'str?',
    'comfyui_negative_prompt': 'str?',
    'comfyui_width': 'int(256,2048)?',
    'comfyui_height': 'int(256,2048)?',
    'comfyui_seed': 'int(-1,999999999)?',
    'comfyui_max_generations': 'int(1,200)?',
    'comfyui_entity_id': 'str?',
    'comfyui_direct_url': 'str?',
    'comfyui_workflow_json': 'str?',
    'comfyui_checkpoint': 'str?',
    'comfyui_workflows': 'str?',
    'comfyui_active_workflow': 'str?',
    'log_level': 'list(debug|info|warning|error)',
    'data_dir': 'str?',
}

# The 17 display/behaviour settings the manifest SHALL NOT offer (FR-037 clause 2).
REMOVED_OPTIONS = (
    'rotation_angle', 'color_enhance', 'contrast', 'dithering_strength',
    'display_mode', 'image_order', 'dithering_method', 'date_overlay',
    'frame_orientation', 'frame_flipped', 'gallery_max_count',
    'gallery_retention_days', 'wakeup_interval', 'sleep_start_hour',
    'sleep_start_minute', 'sleep_end_hour', 'sleep_end_minute',
)


@pytest.fixture
def manifest():
    """Load the add-on manifest next to the tests (Dockerfile.test copies it to /app)."""
    with open(MANIFEST_PATH, 'r') as fh:
        return yaml.safe_load(fh)


def test_kept_options_present_and_typed(manifest):
    """All 20 connection/secret/source/infra options exist in `options:` and `schema:` with
    the IFR-004 types."""
    for key in KEPT_OPTIONS:
        assert key in manifest['options'], f'{key} missing from options:'
        assert key in manifest['schema'], f'{key} missing from schema:'
        assert manifest['schema'][key] == KEPT_SCHEMAS[key], (
            f'{key}: schema is {manifest["schema"][key]!r}, expected {KEPT_SCHEMAS[key]!r}')


def test_display_options_absent_from_manifest(manifest):
    """The 17 display/behaviour settings must NOT appear in `options:` or `schema:`
    (they are owned by the settings page / runtime YAML)."""
    for key in REMOVED_OPTIONS:
        assert key not in manifest['options'], f'{key} must not be an add-on option'
        assert key not in manifest['schema'], f'{key} must not be in the schema'


def test_options_keys_equal_schema_keys(manifest):
    """Manifest invariant: `options:` and `schema:` are the same key set."""
    assert set(manifest['options'].keys()) == set(manifest['schema'].keys())


def test_seed_path_survives_removed_schema(tmp_path):
    """FR-037 clause 3: a field that is no longer an add-on option still seeds
    `DEFAULT_CONFIG` from the environment on the first start, so a legacy value in
    `options.json` keeps working (run.sh exports every option it finds)."""
    config_path = tmp_path / 'config.yaml'
    photo_dir = tmp_path / 'photos'
    photo_dir.mkdir()

    mock_ntp_client = MagicMock()
    mock_ntp_response = MagicMock()
    mock_ntp_response.tx_time = 1700000000.0
    mock_ntp_client.request.return_value = mock_ntp_response

    env = {
        'IMMICH_API_KEY': 'seed-test-key',
        'IMMICH_URL': 'http://seed-test.local',
        'CONFIG_PATH': str(config_path),
        'IMMICH_PHOTO_DEST': str(photo_dir),
        'ADDON_VERSION': '9.9.9-test',
        'BUILD_TIMESTAMP': '2026-01-01 00:00:00 UTC',
        'LOG_LEVEL': 'WARNING',
        # Four legacy values — none of them in the schema any more:
        'ROTATION_ANGLE': '90',
        'FRAME_ORIENTATION': 'portrait',
        'SLEEP_START_HOUR': '22',
        'GALLERY_MAX_COUNT': '42',
    }

    with patch.dict(os.environ, env):
        with patch('ntplib.NTPClient', return_value=mock_ntp_client):
            with patch('watchdog.observers.Observer', return_value=MagicMock()):
                for mod_name in list(sys.modules):
                    if mod_name == 'app' or mod_name.startswith('app.'):
                        del sys.modules[mod_name]
                import app as app_mod

    assert app_mod.DEFAULT_CONFIG['immich']['rotation'] == 90
    assert app_mod.DEFAULT_CONFIG['frame_orientation'] == 'portrait'
    assert app_mod.DEFAULT_CONFIG['immich']['sleep_start_hour'] == 22
    assert app_mod.DEFAULT_CONFIG['gallery']['max_count'] == 42


class TestPersistentDataDir:
    """TC-FR-041 — Persistent data dir (2.12.0): all state lives under one data root so it
    survives a Home Assistant add-on update/reinstall (which recreates the ephemeral /app)."""

    def test_paths_derive_from_data_root(self, tmp_path):
        data_root = tmp_path / 'epfdata'
        data_root.mkdir()
        mock_ntp_client = MagicMock()
        mock_ntp_response = MagicMock()
        mock_ntp_response.tx_time = 1700000000.0
        mock_ntp_client.request.return_value = mock_ntp_response
        env = {
            'IMMICH_API_KEY': 'k',
            'IMMICH_URL': 'http://t.local',
            'ADDON_VERSION': '9.9.9-test',
            'BUILD_TIMESTAMP': '2026-01-01 00:00:00 UTC',
            'LOG_LEVEL': 'WARNING',
            # No CONFIG_PATH / IMMICH_PHOTO_DEST -> both derive from EPF_DATA_DIR.
            'EPF_DATA_DIR': str(data_root),
        }
        with patch.dict(os.environ, env):
            with patch('ntplib.NTPClient', return_value=mock_ntp_client):
                with patch('watchdog.observers.Observer', return_value=MagicMock()):
                    for mod_name in list(sys.modules):
                        if mod_name == 'app' or mod_name.startswith('app.'):
                            del sys.modules[mod_name]
                    import app as app_mod
        assert app_mod.config_path == str(data_root / 'config' / 'config.yaml')
        assert app_mod.photo_dir == str(data_root / 'photos')

    def test_settings_backup_endpoint_returns_a_tarball(self, app_module, flask_client):
        """The one-click off-container backup (/settings/backup) returns a non-empty tarball."""
        resp = flask_client.get('/settings/backup')
        assert resp.status_code == 200
        assert len(resp.data) > 0
