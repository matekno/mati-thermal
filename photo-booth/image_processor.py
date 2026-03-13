#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pipeline de optimizacion de imagen para impresion termica
Entrada: bytes de imagen (JPG/PNG/screenshot desde celular)
Salida: bytes ESC/POS listos para enviar a la impresora
"""

import io
import numpy as np
from PIL import Image, ImageOps, ImageEnhance

import config

# Comandos ESC/POS
_ESC = b'\x1b'
_GS  = b'\x1d'
INIT   = _ESC + b'@'
CENTER = _ESC + b'a\x01'
FEED   = b'\n'
CUT    = _GS  + b'V\x00'


def process(image_bytes: bytes) -> bytes:
    """
    Aplica el pipeline completo y devuelve el comando ESC/POS con la imagen.

    Pipeline:
      1.  Cargar + corregir orientacion EXIF
      2.  Aplanar canal alpha sobre fondo blanco (screenshots RGBA)
      3.  Escala de grises
      4.  Auto-contraste (estira histograma, cutoff=2)
      5.  Brillo  x1.6
      6.  Gamma   1.8  (rescata midtones aplastados)
      7.  Contraste x1.1
      8.  Sharpness x1.5
      9.  Resize a 384px de ancho (LANCZOS)
      10. Floyd-Steinberg dithering -> modo '1'
      11. Pad ancho a multiplo de 8
      12. Pack pixels -> bytes
      13. Construir comando GS v 0 con margenes y corte
    """
    # 1. Cargar + corregir orientacion EXIF
    img = Image.open(io.BytesIO(image_bytes))
    img = ImageOps.exif_transpose(img)

    # 2. Aplanar canal alpha (screenshots PNG/RGBA) sobre fondo blanco
    if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
        background = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'P':
            img = img.convert('RGBA')
        background.paste(img, mask=img.split()[-1])
        img = background

    # 3. Escala de grises
    img = img.convert('L')

    # 4. Auto-contraste — estira histograma antes de tocar brillo
    img = ImageOps.autocontrast(img, cutoff=config.IMAGE_AUTOCONTRAST_CUTOFF)

    # 5. Brillo
    img = ImageEnhance.Brightness(img).enhance(config.IMAGE_BRIGHTNESS)

    # 6. Correccion gamma (rescata midtones aplastados en screenshots oscuros)
    arr = np.array(img, dtype=np.float32) / 255.0
    arr = np.power(arr, 1.0 / config.IMAGE_GAMMA)
    img = Image.fromarray((arr * 255).astype(np.uint8))

    # 7. Contraste
    img = ImageEnhance.Contrast(img).enhance(config.IMAGE_CONTRAST)

    # 8. Sharpness
    img = ImageEnhance.Sharpness(img).enhance(config.IMAGE_SHARPNESS)

    # 9. Resize a ancho de impresion manteniendo aspect ratio
    target_width = config.IMAGE_PRINT_WIDTH
    if img.width != target_width:
        ratio = target_width / img.width
        new_height = int(img.height * ratio)
        img = img.resize((target_width, new_height), Image.Resampling.LANCZOS)

    # 10. Floyd-Steinberg dithering explicito -> B&N
    img = img.convert('1', dither=Image.Dither.FLOYDSTEINBERG)

    # 11. Pad ancho a multiplo de 8
    width, height = img.size
    if width % 8 != 0:
        padded_width = (width // 8 + 1) * 8
        padded = Image.new('1', (padded_width, height), 1)
        padded.paste(img, (0, 0))
        img = padded
        width = padded_width

    # 12. Pack pixels a bytes
    pixels = img.load()
    image_data = bytearray()
    for y in range(height):
        for x in range(0, width, 8):
            byte = 0
            for bit in range(8):
                if x + bit < width:
                    if pixels[x + bit, y] == 0:  # 0 = negro
                        byte |= (1 << (7 - bit))
            image_data.append(byte)

    # 13. Construir comando ESC/POS
    width_bytes = width // 8
    xL = width_bytes & 0xFF
    xH = (width_bytes >> 8) & 0xFF
    yL = height & 0xFF
    yH = (height >> 8) & 0xFF

    command = bytearray()
    command += INIT
    command += CENTER
    command += FEED * config.MARGIN_TOP
    command += _GS + b'v0' + bytes([0, xL, xH, yL, yH]) + bytes(image_data)
    command += FEED * config.MARGIN_BOTTOM
    command += CUT

    return bytes(command)
