#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Codigos de error del Photo Booth - mensajes claros para usuario no tecnico
"""

ERRORS = {
    "E001": "Impresora no encontrada. Verificar que este encendida y conectada por USB.",
    "E002": "Error al imprimir. Verificar que haya papel.",
    "E003": "Foto muy grande. Intentar de nuevo.",
    "E004": "Formato no soportado. Usar la camara del celular.",
    "E005": "Error procesando la foto. Intentar de nuevo.",
    "E006": "Error interno. Reiniciar la aplicacion.",
    "E007": "No se recibio la foto. Intentar de nuevo.",
}


def get_message(code: str) -> str:
    return ERRORS.get(code, f"Error desconocido ({code}).")
