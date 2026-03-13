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


def _get_float(key: str, env_var: str, default: float) -> float:
    """settings.json > env var > hardcoded default"""
    saved = _load_settings().get(key)
    if saved is not None:
        return float(saved)
    return float(os.environ.get(env_var, str(default)))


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
# Pipeline de imagen — defaults hardcodeados (usados por "Restaurar defaults")
# ---------------------------------------------------------------------------
DEFAULT_BRIGHTNESS = 1.3
DEFAULT_GAMMA      = 1.3
DEFAULT_CONTRAST   = 1.2
DEFAULT_SHARPNESS  = 1.5

# Valores activos: settings.json > env var > default
IMAGE_BRIGHTNESS          = _get_float('image_brightness', 'IMAGE_BRIGHTNESS', DEFAULT_BRIGHTNESS)
IMAGE_GAMMA               = _get_float('image_gamma',      'IMAGE_GAMMA',      DEFAULT_GAMMA)
IMAGE_CONTRAST            = _get_float('image_contrast',   'IMAGE_CONTRAST',   DEFAULT_CONTRAST)
IMAGE_SHARPNESS           = _get_float('image_sharpness',  'IMAGE_SHARPNESS',  DEFAULT_SHARPNESS)
IMAGE_AUTOCONTRAST_CUTOFF = int(os.environ.get("IMAGE_AUTOCONTRAST_CUTOFF", "2"))
IMAGE_PRINT_WIDTH         = int(os.environ.get("IMAGE_PRINT_WIDTH", "384"))

# Margenes ESC/POS (en lineas de feed)
MARGIN_TOP    = int(os.environ.get("MARGIN_TOP", "6"))
MARGIN_BOTTOM = int(os.environ.get("MARGIN_BOTTOM", "8"))

# Tamano maximo de imagen aceptado (bytes) - 10MB
MAX_IMAGE_SIZE = int(os.environ.get("MAX_IMAGE_SIZE", str(10 * 1024 * 1024)))
