#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Configuracion del Photo Booth
Valores por defecto + override via variables de entorno
"""

import os

# Servidor Flask
HOST = os.environ.get("PHOTOBOOTH_HOST", "0.0.0.0")
PORT = int(os.environ.get("PHOTOBOOTH_PORT", "5000"))

# Impresora
PRINTER_NAME = os.environ.get("PRINTER_NAME", "XP-58")

# Pipeline de imagen
IMAGE_BRIGHTNESS = float(os.environ.get("IMAGE_BRIGHTNESS", "1.3"))   # +30%
IMAGE_CONTRAST = float(os.environ.get("IMAGE_CONTRAST", "1.4"))       # +40%
IMAGE_AUTOCONTRAST_CUTOFF = int(os.environ.get("IMAGE_AUTOCONTRAST_CUTOFF", "2"))
IMAGE_PRINT_WIDTH = int(os.environ.get("IMAGE_PRINT_WIDTH", "384"))   # px (58mm paper)

# Margenes ESC/POS (en lineas de feed)
MARGIN_TOP = int(os.environ.get("MARGIN_TOP", "6"))
MARGIN_BOTTOM = int(os.environ.get("MARGIN_BOTTOM", "8"))

# Tamano maximo de imagen aceptado (bytes) - 10MB
MAX_IMAGE_SIZE = int(os.environ.get("MAX_IMAGE_SIZE", str(10 * 1024 * 1024)))
