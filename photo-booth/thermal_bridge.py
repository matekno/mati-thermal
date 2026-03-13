#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wrapper delgado sobre printer.py del directorio padre.
Concentra el hack de sys.path en un solo lugar.
"""

import sys
import os

# Resolver ruta al directorio padre (donde vive printer.py)
if getattr(sys, 'frozen', False):
    # Ejecutable PyInstaller: printer.py fue empaquetado junto al .exe
    _BASE = os.path.dirname(sys.executable)
else:
    # Script normal: subir un nivel desde photo-booth/
    _BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if _BASE not in sys.path:
    sys.path.insert(0, _BASE)

from printer import ThermalPrinter  # noqa: E402

import config

_printer = ThermalPrinter(config.PRINTER_NAME)


def is_available() -> bool:
    """Devuelve True si la impresora esta disponible."""
    return _printer.is_available()


def print_photo_ticket(escpos_data: bytes) -> bool:
    """
    Envia el comando ESC/POS pre-armado a la impresora.
    Devuelve True en exito, lanza Exception en fallo.
    """
    return _printer.print_raw(escpos_data)
