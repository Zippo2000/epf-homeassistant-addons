# cython: language_level=3
# cython: boundscheck=False, wraparound=False, nonecheck=False

import numpy as np
cimport numpy as np
cimport cython
from libc.math cimport pow
from PIL import Image
from libc.stdint cimport uint16_t, uint32_t

# Constants
EPD_W = 800
EPD_H = 480

ctypedef np.float32_t FLOAT_TYPE
ctypedef np.uint8_t UINT8_TYPE

cdef uint32_t sqDiff(uint16_t a, uint16_t b) nogil:
    return (a - b) * (a - b)

cdef int closestColor(uint16_t r, uint16_t g, uint16_t b, double[:, :] linearPalette) nogil:
    cdef int color = 0
    cdef uint32_t best = 2**32 - 1
    cdef uint32_t dist
    cdef int i, j
    cdef double rr, gg, bb
    
    for i in range(linearPalette.shape[0]):
        rr = linearPalette[i, 0]
        gg = linearPalette[i, 1]
        bb = linearPalette[i, 2]
        
        dist = (((1063 * sqDiff(r, <uint16_t>(rr * 255)) // 5000)) + ((447 * sqDiff(g, <uint16_t>(gg * 255)) // 625)) + ((361 * sqDiff(b, <uint16_t>(bb * 255)) // 5000)))
        
        if dist < best:
            if dist == 0:
                return i
            color = i
            best = dist
    
    return color

cdef double gamma_linear(double inp) nogil:
    if inp > 0.04045:
        return pow((inp + 0.055) / (1.0 + 0.055), 2.4)
    return inp / 12.92

def load_scaled(image, angle, display_mode='fit', target_width=EPD_W, target_height=EPD_H):
    if isinstance(image, str):
        img = Image.open(image)
    else:
        img = image.copy()
    
    img = img.convert('RGB')
    img = img.rotate(angle, expand=True)
    
    cdef int tw = target_width
    cdef int th = target_height
    
    if display_mode == 'fill':
        orig_ratio = img.width / img.height
        target_ratio = tw / th
        
        if orig_ratio > target_ratio:
            new_height = th
            new_width = int(new_height * orig_ratio)
            img = img.resize((new_width, new_height), Image.LANCZOS)
            left = (new_width - tw) // 2
            img = img.crop((left, 0, left + tw, th))
        else:
            new_width = tw
            new_height = int(new_width / orig_ratio)
            img = img.resize((new_width, new_height), Image.LANCZOS)
            top = (new_height - th) // 2
            img = img.crop((0, top, tw, top + th))
    else:
        orig_ratio = img.width / img.height
        target_ratio = tw / th
        
        if orig_ratio > target_ratio:
            new_width = tw
            new_height = int(new_width / orig_ratio)
        else:
            new_height = th
            new_width = int(new_height * orig_ratio)
        
        img = img.resize((new_width, new_height), Image.LANCZOS)
        bg = Image.new('RGB', (tw, th), (255, 255, 255))
        offset = ((tw - new_width) // 2, (th - new_height) // 2)
        bg.paste(img, offset)
        return bg
    
    return img

def convert_image(input_image, preview_path=None, dithering_strength=1.0, palette=None):
    cdef np.ndarray[np.uint8_t, ndim=3] img_array = np.array(input_image, dtype=np.uint8)
    cdef double[:, :] epd_colors
    if palette is None:
        # Default path: the hand-tuned reference, unchanged, so an uncalibrated
        # render is byte-identical to before calibration existed.
        epd_colors = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [1.0, 0.953, 0.220], [0.749, 0.0, 0.0], [0.392, 0.251, 1.0], [0.263, 0.541, 0.110]], dtype=np.float64)
    else:
        # Calibration (FR-038): a measured 6x3 palette in 0..255, normalised to 0..1.
        epd_colors = (np.asarray(palette, dtype=np.float64) / 255.0).reshape(6, 3)
    cdef int height = img_array.shape[0]
    cdef int width = img_array.shape[1]
    cdef np.ndarray[np.uint8_t, ndim=3] pixels = np.zeros((height, width, 3), dtype=np.uint8)
    cdef np.ndarray[np.uint8_t, ndim=3] output_img = np.zeros((height, width, 3), dtype=np.uint8)
    
    cdef int x, y, c, best, i
    cdef double diff, min_diff, scaled_diff, new_val
    
    for y in range(height):
        for x in range(width):
            for c in range(3):
                pixels[y, x, c] = img_array[y, x, c]
    
    for y in range(height):
        for x in range(width):
            min_diff = 1e10
            best = 0
            
            for c in range(epd_colors.shape[0]):
                diff = 0
                for i in range(3):
                    diff += (pixels[y, x, i] / 255.0 - epd_colors[c, i]) ** 2
                
                if diff < min_diff:
                    min_diff = diff
                    best = c
            
            for c in range(3):
                diff = (pixels[y, x, c] / 255.0 - epd_colors[best, c])
                scaled_diff = diff * dithering_strength
                
                if x+1 < width:
                    new_val = pixels[y, x+1, c] + (scaled_diff * 7.0/16.0 * 255.0)
                    pixels[y, x+1, c] = <np.uint8_t>min(max(new_val, 0.0), 255.0)
                
                if x-1 >= 0 and y+1 < height:
                    new_val = pixels[y+1, x-1, c] + (scaled_diff * 3.0/16.0 * 255.0)
                    pixels[y+1, x-1, c] = <np.uint8_t>min(max(new_val, 0.0), 255.0)
                
                if y+1 < height:
                    new_val = pixels[y+1, x, c] + (scaled_diff * 5.0/16.0 * 255.0)
                    pixels[y+1, x, c] = <np.uint8_t>min(max(new_val, 0.0), 255.0)
                
                if x+1 < width and y+1 < height:
                    new_val = pixels[y+1, x+1, c] + (scaled_diff * 1.0/16.0 * 255.0)
                    pixels[y+1, x+1, c] = <np.uint8_t>min(max(new_val, 0.0), 255.0)
            
            for c in range(3):
                output_img[y, x, c] = <np.uint8_t>(epd_colors[best, c] * 255.0)
    
    return output_img

cdef int closestColor_Atkinson(int r, int g, int b, double[:, :] epd_colors) nogil:
    cdef int color = 0
    cdef double best = 1e10
    cdef double dist
    cdef int i
    cdef double rr, gg, bb
    
    for i in range(epd_colors.shape[0]):
        rr = epd_colors[i, 0]
        gg = epd_colors[i, 1]
        bb = epd_colors[i, 2]
        
        dist = (((1063 * sqDiff(<uint16_t>r, <uint16_t>(rr * 255)) // 5000)) + ((447 * sqDiff(<uint16_t>g, <uint16_t>(gg * 255)) // 625)) + ((361 * sqDiff(<uint16_t>b, <uint16_t>(bb * 255)) // 5000)))
        
        if dist < best:
            if dist == 0:
                return i
            color = i
            best = dist
    
    return color

cdef double sqDiff_Atkinson(double a, double b) nogil:
    return (a - b) * (a - b)

def convert_image_atkinson(input_image, preview_path=None, dithering_strength=1.0, palette=None):
    cdef np.ndarray[np.uint8_t, ndim=3] img_array = np.array(input_image, dtype=np.uint8)
    cdef double[:, :] epd_colors
    if palette is None:
        # Default path: the hand-tuned reference, unchanged, so an uncalibrated
        # render is byte-identical to before calibration existed.
        epd_colors = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [1.0, 0.953, 0.220], [0.749, 0.0, 0.0], [0.392, 0.251, 1.0], [0.263, 0.541, 0.110]], dtype=np.float64)
    else:
        # Calibration (FR-038): a measured 6x3 palette in 0..255, normalised to 0..1.
        epd_colors = (np.asarray(palette, dtype=np.float64) / 255.0).reshape(6, 3)
    cdef int height = img_array.shape[0]
    cdef int width = img_array.shape[1]
    cdef np.ndarray[np.uint8_t, ndim=3] pixels = np.zeros((height, width, 3), dtype=np.uint8)
    cdef np.ndarray[np.uint8_t, ndim=3] output_img = np.zeros((height, width, 3), dtype=np.uint8)
    
    cdef int x, y, c, best, i
    cdef double diff, min_diff, scaled_diff, error_value, new_val
    
    for y in range(height):
        for x in range(width):
            for c in range(3):
                pixels[y, x, c] = img_array[y, x, c]
    
    for y in range(height):
        for x in range(width):
            min_diff = 1e10
            best = 0
            
            for c in range(epd_colors.shape[0]):
                diff = 0.0
                for i in range(3):
                    diff += (pixels[y, x, i] / 255.0 - epd_colors[c, i]) ** 2
                
                if diff < min_diff:
                    min_diff = diff
                    best = c
            
            for c in range(3):
                diff = (pixels[y, x, c] / 255.0 - epd_colors[best, c])
                scaled_diff = diff * dithering_strength * 0.75
                
                if x+1 < width:
                    error_value = scaled_diff * (1.0/8.0) * 255.0
                    new_val = pixels[y, x+1, c] + error_value
                    pixels[y, x+1, c] = <np.uint8_t>min(max(new_val, 0.0), 255.0)
                
                if x+2 < width:
                    error_value = scaled_diff * (1.0/8.0) * 255.0
                    new_val = pixels[y, x+2, c] + error_value
                    pixels[y, x+2, c] = <np.uint8_t>min(max(new_val, 0.0), 255.0)
                
                if x-1 >= 0 and y+1 < height:
                    error_value = scaled_diff * (1.0/8.0) * 255.0
                    new_val = pixels[y+1, x-1, c] + error_value
                    pixels[y+1, x-1, c] = <np.uint8_t>min(max(new_val, 0.0), 255.0)
                
                if y+1 < height:
                    error_value = scaled_diff * (1.0/8.0) * 255.0
                    new_val = pixels[y+1, x, c] + error_value
                    pixels[y+1, x, c] = <np.uint8_t>min(max(new_val, 0.0), 255.0)
                
                if x+1 < width and y+1 < height:
                    error_value = scaled_diff * (1.0/8.0) * 255.0
                    new_val = pixels[y+1, x+1, c] + error_value
                    pixels[y+1, x+1, c] = <np.uint8_t>min(max(new_val, 0.0), 255.0)
                
                if y+2 < height:
                    error_value = scaled_diff * (1.0/8.0) * 255.0
                    new_val = pixels[y+2, x, c] + error_value
                    pixels[y+2, x, c] = <np.uint8_t>min(max(new_val, 0.0), 255.0)
            
            for c in range(3):
                output_img[y, x, c] = <np.uint8_t>(epd_colors[best, c] * 255.0)
    
    return output_img
