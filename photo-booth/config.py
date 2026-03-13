#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Configuracion del Photo Booth
Valores por defecto + override via variables de entorno + settings.json
"""

import os
import sys
import json

# ---------------------------------------------------------------------------
# Settings persistidos en JSON al lado del exe (o del script en dev)
# ---------------------------------------------------------------------------
if getattr(sys, 'frozen', False):
    _SETTINGS_DIR = os.path.dirname(sys.executable)
else:
    _SETTINGS_DIR = os.path.dirname(os.path.abspath(__file__))

_SETTINGS_FILE = os.path.join(_SETTINGS_DIR, 'photobooth_settings.json')


def _load_settings() -> dict:
    try:
        with open(_SETTINGS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def save_setting(key: str, value):
    settings = _load_settings()
    settings[key] = value
    try:
        with open(_SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Servidor Flask
# ---------------------------------------------------------------------------
HOST = os.environ.get("PHOTOBOOTH_HOST", "0.0.0.0")
PORT = int(os.environ.get("PHOTOBOOTH_PORT", "5000"))

# ---------------------------------------------------------------------------
# Impresora: settings.json > env var > default
# ---------------------------------------------------------------------------
PRINTER_NAME = (
    _load_settings().get('printer_name')
    or os.environ.get("PRINTER_NAME", "XP-58")
)

# ---------------------------------------------------------------------------
# Pipeline de imagen
# ---------------------------------------------------------------------------
IMAGE_BRIGHTNESS          = float(os.environ.get("IMAGE_BRIGHTNESS", "1.6"))
IMAGE_GAMMA               = float(os.environ.get("IMAGE_GAMMA", "1.8"))
IMAGE_CONTRAST            = float(os.environ.get("IMAGE_CONTRAST", "1.1"))
IMAGE_SHARPNESS           = float(os.environ.get("IMAGE_SHARPNESS", "1.5"))
IMAGE_AUTOCONTRAST_CUTOFF = int(os.environ.get("IMAGE_AUTOCONTRAST_CUTOFF", "2"))
IMAGE_PRINT_WIDTH         = int(os.environ.get("IMAGE_PRINT_WIDTH", "384"))

# Margenes ESC/POS (en lineas de feed)
MARGIN_TOP    = int(os.environ.get("MARGIN_TOP", "6"))
MARGIN_BOTTOM = int(os.environ.get("MARGIN_BOTTOM", "8"))

# Tamano maximo de imagen aceptado (bytes) - 10MB
MAX_IMAGE_SIZE = int(os.environ.get("MAX_IMAGE_SIZE", str(10 * 1024 * 1024)))
