#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pipeline de optimizacion de imagen para impresion termica
Entrada: bytes de imagen (JPG/PNG desde celular)
Salida: bytes ESC/POS listos para enviar a la impresora
"""

import io
from PIL import Image, ImageOps, ImageEnhance, ImageFilter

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
      1. Cargar y corregir orientacion EXIF
      2. Escala de grises
      3. Resize a 384px de ancho (LANCZOS)
      4. Auto-contraste (cutoff=2)
      5. Brillo +30%
      6. Contraste +40%
      7. Sharpen
      8. Dithering Floyd-Steinberg (convert '1')
      9. Pad ancho a multiplo de 8
     10. Pack pixels -> bytes
     11. Construir comando GS v 0 con margenes y corte
    """
    # 1. Cargar y corregir orientacion EXIF
    img = Image.open(io.BytesIO(image_bytes))
    img = ImageOps.exif_transpose(img)

    # 2. Escala de grises
    img = img.convert('L')

    # 3. Resize a ancho de impresion manteniendo aspect ratio
    target_width = config.IMAGE_PRINT_WIDTH
    if img.width != target_width:
        ratio = target_width / img.width
        new_height = int(img.height * ratio)
        img = img.resize((target_width, new_height), Image.Resampling.LANCZOS)

    # 4. Auto-contraste
    img = ImageOps.autocontrast(img, cutoff=config.IMAGE_AUTOCONTRAST_CUTOFF)

    # 5. Brillo
    img = ImageEnhance.Brightness(img).enhance(config.IMAGE_BRIGHTNESS)

    # 6. Contraste
    img = ImageEnhance.Contrast(img).enhance(config.IMAGE_CONTRAST)

    # 7. Sharpen
    img = img.filter(ImageFilter.SHARPEN)

    # 8. Floyd-Steinberg dithering (B&N con tramado)
    img = img.convert('1')

    # 9. Pad ancho a multiplo de 8
    width, height = img.size
    if width % 8 != 0:
        padded_width = (width // 8 + 1) * 8
        padded = Image.new('1', (padded_width, height), 1)
        padded.paste(img, (0, 0))
        img = padded
        width = padded_width

    # 10. Pack pixels a bytes (mas rapido con image.load())
    pixels = img.load()
    image_data = bytearray()
    for y in range(height):
        for x in range(0, width, 8):
            byte = 0
            for bit in range(8):
                if x + bit < width:
                    # En modo '1': 0=negro, 255=blanco
                    if pixels[x + bit, y] == 0:
                        byte |= (1 << (7 - bit))
            image_data.append(byte)

    # 11. Construir comando ESC/POS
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
