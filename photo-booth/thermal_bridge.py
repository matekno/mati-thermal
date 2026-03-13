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
    # Ejecutable PyInstaller: printer.py se extrae a sys._MEIPASS (temp dir)
    _BASE = sys._MEIPASS
else:
    # Script normal: subir un nivel desde photo-booth/
    _BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if _BASE not in sys.path:
    sys.path.insert(0, _BASE)

from printer import ThermalPrinter  # noqa: E402

import win32print

import config

_printer = ThermalPrinter(config.PRINTER_NAME)


def list_printers() -> list:
    """Lista las impresoras instaladas en Windows."""
    try:
        printers = win32print.EnumPrinters(
            win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS,
            None, 1,
        )
        return [p[2] for p in printers]
    except Exception:
        return []


def set_printer(name: str):
    """Cambia la impresora activa y persiste la seleccion."""
    global _printer
    config.PRINTER_NAME = name
    config.save_setting('printer_name', name)
    _printer = ThermalPrinter(name)


def is_available() -> bool:
    """Devuelve True si la impresora activa esta disponible."""
    return _printer.is_available()


def print_photo_ticket(escpos_data: bytes) -> bool:
    """
    Envia el comando ESC/POS pre-armado a la impresora.
    Devuelve True en exito, lanza Exception en fallo.
    """
    return _printer.print_raw(escpos_data)
