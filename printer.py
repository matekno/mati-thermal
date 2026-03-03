#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Impresora Térmica Xprinter XP-58IIH - Módulo Simplificado
Solo impresión RAW e imágenes
"""

import win32print
from PIL import Image


class ThermalPrinter:
    """Impresora térmica para datos RAW e imágenes"""
    
    def __init__(self, printer_name="XP-58"):
        self.printer_name = printer_name
        
        # Comandos ESC/POS básicos para uso externo
        self.ESC = b'\x1b'
        self.GS = b'\x1d'
        self.INIT = self.ESC + b'@'
        self.CUT = self.GS + b'V\x00'
        self.FEED = b'\n'
        self.BOLD_ON = self.ESC + b'E\x01'
        self.BOLD_OFF = self.ESC + b'E\x00'
        self.CENTER = self.ESC + b'a\x01'
        self.LEFT = self.ESC + b'a\x00'
        self.DOUBLE_HEIGHT = self.ESC + b'!\x10'
        self.NORMAL_SIZE = self.ESC + b'!\x00'
    
    def print_raw(self, data):
        """Enviar datos RAW a la impresora"""
        try:
            printer_handle = win32print.OpenPrinter(self.printer_name)
            win32print.StartDocPrinter(printer_handle, 1, ("Cola Impresion", None, "RAW"))
            win32print.StartPagePrinter(printer_handle)
            win32print.WritePrinter(printer_handle, data)
            win32print.EndPagePrinter(printer_handle)
            win32print.EndDocPrinter(printer_handle)
            win32print.ClosePrinter(printer_handle)
            return True
        except Exception as e:
            raise Exception(f"Error impresión: {e}")
    
    def print_raw_data(self, raw_data):
        """Imprimir datos RAW pre-formateados (alias para compatibilidad)"""
        if isinstance(raw_data, str):
            raw_data = raw_data.encode('latin-1', errors='ignore')
        return self.print_raw(raw_data)
    
    def print_image(self, image_path):
        """Imprimir imagen BMP/PNG/JPG"""
        try:
            # Procesar imagen
            image = Image.open(image_path)
            
            # Redimensionar si es necesario (máximo 384px para 58mm)
            if image.width > 384:
                ratio = 384 / image.width
                new_height = int(image.height * ratio)
                image = image.resize((384, new_height), Image.Resampling.LANCZOS)
            
            # Convertir a blanco y negro
            image = image.convert('1')
            
            # Ajustar ancho a múltiplo de 8
            width, height = image.size
            if width % 8 != 0:
                new_width = (width // 8 + 1) * 8
                new_image = Image.new('1', (new_width, height), 1)
                new_image.paste(image, (0, 0))
                image = new_image
                width = new_width
            
            # Convertir a bytes
            image_data = []
            for y in range(height):
                for x in range(0, width, 8):
                    byte = 0
                    for bit in range(8):
                        if x + bit < width:
                            pixel = image.getpixel((x + bit, y))
                            if pixel == 0:  # Negro
                                byte |= (1 << (7 - bit))
                    image_data.append(byte)
            
            # Crear comando de impresión
            command = self.INIT + self.CENTER
            
            # Comando ESC/POS para imagen: GS v 0 m xL xH yL yH [data]
            width_bytes = width // 8
            m = 0
            xL = width_bytes & 0xFF
            xH = (width_bytes >> 8) & 0xFF
            yL = height & 0xFF
            yH = (height >> 8) & 0xFF
            
            command += self.GS + b'v0' + bytes([m, xL, xH, yL, yH]) + bytes(image_data)
            command += self.FEED + self.CUT
            
            return self.print_raw(command)
            
        except Exception as e:
            raise Exception(f"Error imagen: {e}")
    
    def get_escpos_commands(self):
        """Obtener comandos ESC/POS para generadores externos"""
        return {
            'INIT': self.INIT,
            'CUT': self.CUT,
            'FEED': self.FEED,
            'BOLD_ON': self.BOLD_ON,
            'BOLD_OFF': self.BOLD_OFF,
            'CENTER': self.CENTER,
            'LEFT': self.LEFT,
            'DOUBLE_HEIGHT': self.DOUBLE_HEIGHT,
            'NORMAL_SIZE': self.NORMAL_SIZE,
            'ESC': self.ESC,
            'GS': self.GS
        }
    
    def is_available(self):
        """Verificar si la impresora está disponible"""
        try:
            printer_handle = win32print.OpenPrinter(self.printer_name)
            win32print.ClosePrinter(printer_handle)
            return True
        except:
            return False