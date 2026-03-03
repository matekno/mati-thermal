#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Impresora Térmica Xprinter XP-58IIH - Versión Optimizada
Método confirmado: RAW USB Directo usando win32print
Device ID: USBPRINT\\UnknownPrinter\\7&32c2c158&0&USB001
USB: VID_0483&PID_070B
"""

import win32print
import win32api
from datetime import datetime
import time
import os
from PIL import Image, ImageOps
import math

class XprinterThermal:
    def __init__(self, printer_name="XP-58"):
        self.printer_name = printer_name
        
        # Comandos ESC/POS para impresora térmica
        self.ESC = b'\x1b'
        self.GS = b'\x1d'
        self.INIT = self.ESC + b'@'  # Inicializar impresora
        self.CUT = self.GS + b'V\x00'  # Cortar papel
        self.FEED = b'\n'
        self.BOLD_ON = self.ESC + b'E\x01'  # Negrita ON
        self.BOLD_OFF = self.ESC + b'E\x00'  # Negrita OFF
        self.CENTER = self.ESC + b'a\x01'  # Centrar texto
        self.LEFT = self.ESC + b'a\x00'  # Alinear izquierda
        self.RIGHT = self.ESC + b'a\x02'  # Alinear derecha
        self.UNDERLINE_ON = self.ESC + b'-\x01'  # Subrayado ON
        self.UNDERLINE_OFF = self.ESC + b'-\x00'  # Subrayado OFF
        self.DOUBLE_HEIGHT = self.ESC + b'!\x10'  # Doble altura
        self.DOUBLE_WIDTH = self.ESC + b'!\x20'  # Doble ancho
        self.NORMAL_SIZE = self.ESC + b'!\x00'  # Tamaño normal
        
        # Comandos para imágenes
        self.IMAGE_MODE = self.GS + b'v0'  # Modo imagen
        
        # Configuración para impresora de 58mm
        self.MAX_WIDTH_PIXELS = 384  # Ancho máximo en píxeles para 58mm
        
        # Información de la impresora
        self.USB_VID = 0x0483
        self.USB_PID = 0x070B
        self.DEVICE_ID = "USBPRINT\\UnknownPrinter\\7&32c2c158&0&USB001"
        
    def print_raw(self, data):
        """Enviar datos RAW directamente a la impresora"""
        try:
            # Abrir la impresora
            printer_handle = win32print.OpenPrinter(self.printer_name)
            
            # Crear trabajo de impresión
            job_info = win32print.StartDocPrinter(
                printer_handle, 
                1, 
                ("Impresion Termica", None, "RAW")
            )
            
            # Enviar datos
            win32print.StartPagePrinter(printer_handle)
            win32print.WritePrinter(printer_handle, data)
            win32print.EndPagePrinter(printer_handle)
            
            # Finalizar
            win32print.EndDocPrinter(printer_handle)
            win32print.ClosePrinter(printer_handle)
            
            return True
            
        except Exception as e:
            print(f"Error en impresión: {e}")
            return False
    
    def print_text(self, text, align="left", bold=False, underline=False, 
                   double_height=False, double_width=False, cut=True):
        """Imprimir texto con formato"""
        try:
            # Construir comando
            command = self.INIT  # Inicializar
            
            # Alineación
            if align == "center":
                command += self.CENTER
            elif align == "right":
                command += self.RIGHT
            else:
                command += self.LEFT
            
            # Formato de texto
            if double_height or double_width:
                if double_height and double_width:
                    command += self.ESC + b'!\x30'  # Ambos
                elif double_height:
                    command += self.DOUBLE_HEIGHT
                elif double_width:
                    command += self.DOUBLE_WIDTH
            else:
                command += self.NORMAL_SIZE
            
            if bold:
                command += self.BOLD_ON
            
            if underline:
                command += self.UNDERLINE_ON
            
            # Agregar texto
            if isinstance(text, str):
                text = text.encode('utf-8', errors='ignore')
            command += text + self.FEED
            
            # Resetear formato
            if bold:
                command += self.BOLD_OFF
            if underline:
                command += self.UNDERLINE_OFF
            
            # Cortar papel si se solicita
            if cut:
                command += self.FEED + self.CUT
            
            return self.print_raw(command)
            
        except Exception as e:
            print(f"Error al imprimir texto: {e}")
            return False
    
    def print_receipt(self, items, total=None, header="RECIBO", footer="Gracias por su compra"):
        """Imprimir un recibo completo"""
        try:
            # Construir recibo
            receipt = self.INIT
            
            # Encabezado
            receipt += self.CENTER + self.BOLD_ON + self.DOUBLE_HEIGHT
            receipt += header.encode('utf-8') + self.FEED
            receipt += self.BOLD_OFF + self.NORMAL_SIZE
            
            # Fecha y hora
            receipt += f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n".encode('utf-8')
            receipt += self.LEFT + ("-" * 32).encode('utf-8') + self.FEED
            
            # Items
            for item in items:
                if isinstance(item, dict):
                    name = item.get('name', 'Item')
                    price = item.get('price', 0.00)
                    qty = item.get('qty', 1)
                    
                    line = f"{name[:20]:<20} ${price*qty:>8.2f}\n"
                    if qty > 1:
                        line = f"{name[:15]:<15} {qty}x${price:.2f} ${price*qty:>8.2f}\n"
                    
                    receipt += line.encode('utf-8')
                else:
                    receipt += str(item).encode('utf-8') + self.FEED
            
            # Total
            if total is not None:
                receipt += ("-" * 32).encode('utf-8') + self.FEED
                receipt += self.BOLD_ON
                receipt += f"TOTAL: ${total:>22.2f}\n".encode('utf-8')
                receipt += self.BOLD_OFF
            
            # Pie de página
            receipt += self.FEED + self.CENTER
            receipt += footer.encode('utf-8') + self.FEED
            
            # Cortar
            receipt += self.FEED + self.FEED + self.CUT
            
            return self.print_raw(receipt)
            
        except Exception as e:
            print(f"Error al imprimir recibo: {e}")
            return False
    
    def print_barcode_text(self, code, title="Código"):
        """Imprimir código como texto (simulando código de barras)"""
        try:
            command = self.INIT
            
            # Título
            command += self.CENTER + self.BOLD_ON
            command += title.encode('utf-8') + self.FEED
            command += self.BOLD_OFF
            
            # Código en formato especial
            command += self.CENTER
            command += f"*{code}*\n".encode('utf-8')
            command += f"{code}\n".encode('utf-8')
            
            command += self.FEED + self.CUT
            
            return self.print_raw(command)
            
        except Exception as e:
            print(f"Error al imprimir código: {e}")
            return False
    
    def process_image(self, image_path, max_width=None):
        """Procesar imagen BMP para impresión térmica"""
        try:
            if max_width is None:
                max_width = self.MAX_WIDTH_PIXELS
            
            # Abrir imagen
            if not os.path.exists(image_path):
                print(f"Error: No se encuentra el archivo {image_path}")
                return None
            
            print(f"Procesando imagen: {image_path}")
            image = Image.open(image_path)
            
            # Mostrar información original
            print(f"Tamaño original: {image.size[0]}x{image.size[1]} píxeles")
            print(f"Modo: {image.mode}")
            
            # Convertir a escala de grises si es necesario
            if image.mode != 'L':
                print("Convirtiendo a escala de grises...")
                image = image.convert('L')
            
            # Redimensionar si es necesario manteniendo proporción
            width, height = image.size
            if width > max_width:
                ratio = max_width / width
                new_height = int(height * ratio)
                print(f"Redimensionando a: {max_width}x{new_height} píxeles")
                image = image.resize((max_width, new_height), Image.Resampling.LANCZOS)
            
            # Convertir a blanco y negro (1 bit)
            print("Convirtiendo a blanco y negro...")
            image = image.convert('1')
            
            print(f"Imagen procesada: {image.size[0]}x{image.size[1]} píxeles")
            return image
            
        except Exception as e:
            print(f"Error al procesar imagen: {e}")
            return None
    
    def image_to_thermal_data(self, image):
        """Convertir imagen a datos para impresora térmica"""
        try:
            width, height = image.size
            
            # Asegurar que el ancho sea múltiplo de 8
            if width % 8 != 0:
                new_width = (width // 8 + 1) * 8
                new_image = Image.new('1', (new_width, height), 1)  # Fondo blanco
                new_image.paste(image, (0, 0))
                image = new_image
                width = new_width
            
            # Convertir imagen a bytes
            image_data = []
            
            for y in range(height):
                line_data = []
                for x in range(0, width, 8):
                    byte = 0
                    for bit in range(8):
                        if x + bit < width:
                            pixel = image.getpixel((x + bit, y))
                            # Si el pixel es negro (0), establecer el bit
                            if pixel == 0:
                                byte |= (1 << (7 - bit))
                    line_data.append(byte)
                image_data.extend(line_data)
            
            return bytes(image_data), width, height
            
        except Exception as e:
            print(f"Error al convertir imagen a datos térmicos: {e}")
            return None, 0, 0
    
    def print_image(self, image_path, cut=True):
        """Imprimir imagen BMP"""
        try:
            print(f"\n=== IMPRIMIENDO IMAGEN: {image_path} ===")
            
            # Procesar imagen
            processed_image = self.process_image(image_path)
            if processed_image is None:
                return False
            
            # Convertir a datos térmicos
            image_data, width, height = self.image_to_thermal_data(processed_image)
            if image_data is None:
                return False
            
            print(f"Datos de imagen: {len(image_data)} bytes")
            print(f"Dimensiones finales: {width}x{height} píxeles")
            
            # Construir comando de impresión
            command = self.INIT  # Inicializar
            command += self.CENTER  # Centrar imagen
            
            # Comando ESC/POS para imagen raster
            # GS v 0 m xL xH yL yH d1...dk
            width_bytes = width // 8
            
            # Parámetros de la imagen
            m = 0  # Modo normal
            xL = width_bytes & 0xFF
            xH = (width_bytes >> 8) & 0xFF
            yL = height & 0xFF
            yH = (height >> 8) & 0xFF
            
            # Construir comando completo
            command += self.GS + b'v0' + bytes([m, xL, xH, yL, yH]) + image_data
            
            # Alimentar papel y cortar si se solicita
            command += self.FEED + self.FEED
            if cut:
                command += self.CUT
            
            # Enviar a impresora
            print("Enviando imagen a la impresora...")
            result = self.print_raw(command)
            
            if result:
                print("¡Imagen impresa exitosamente!")
            else:
                print("Error al imprimir imagen")
            
            return result
            
        except Exception as e:
            print(f"Error al imprimir imagen: {e}")
            return False
    
    def print_image_with_text(self, image_path, title="", footer="", cut=True):
        """Imprimir imagen con texto superior e inferior"""
        try:
            # Imprimir título si se proporciona
            if title:
                self.print_text(title, align="center", bold=True, cut=False)
                time.sleep(0.5)
            
            # Imprimir imagen
            result = self.print_image(image_path, cut=False)
            
            if result and footer:
                time.sleep(0.5)
                self.print_text(footer, align="center", cut=cut)
            elif result and cut:
                # Solo cortar si no hay footer
                self.print_raw(self.FEED + self.CUT)
            
            return result
            
        except Exception as e:
            print(f"Error al imprimir imagen con texto: {e}")
            return False
    
    def test_printer(self):
        """Prueba completa de la impresora"""
        print("Ejecutando prueba completa de la impresora...")
        
        # Prueba básica
        print("1. Prueba básica...")
        if not self.print_text("PRUEBA BASICA\nImpresora funcionando correctamente"):
            return False
        
        time.sleep(1)
        
        # Prueba de formato
        print("2. Prueba de formato...")
        if not self.print_text("TEXTO CENTRADO", align="center", bold=True):
            return False
        
        time.sleep(1)
        
        # Prueba de recibo
        print("3. Prueba de recibo...")
        items = [
            {"name": "Producto 1", "price": 10.50, "qty": 2},
            {"name": "Producto 2", "price": 5.25, "qty": 1},
            {"name": "Descuento", "price": -2.00, "qty": 1}
        ]
        
        if not self.print_receipt(items, total=24.25, header="PRUEBA RECIBO"):
            return False
        
        print("¡Todas las pruebas completadas exitosamente!")
        return True
    
    def get_printer_status(self):
        """Obtener estado de la impresora"""
        try:
            printer_handle = win32print.OpenPrinter(self.printer_name)
            printer_info = win32print.GetPrinter(printer_handle, 2)
            win32print.ClosePrinter(printer_handle)
            
            return {
                "name": printer_info["pPrinterName"],
                "port": printer_info["pPortName"],
                "driver": printer_info["pDriverName"],
                "status": printer_info["Status"],
                "jobs": printer_info["cJobs"]
            }
        except Exception as e:
            print(f"Error al obtener estado: {e}")
            return None

def main():
    """Función principal con menú interactivo"""
    print("=== XPRINTER XP-58IIH - VERSIÓN OPTIMIZADA ===")
    print("Método: RAW USB Directo (CONFIRMADO FUNCIONANDO)")
    print("Device ID: USBPRINT\\UnknownPrinter\\7&32c2c158&0&USB001")
    print()
    
    printer = XprinterThermal("XP-58")
    
    # Verificar estado de la impresora
    status = printer.get_printer_status()
    if status:
        print(f"Impresora detectada: {status['name']}")
        print(f"Puerto: {status['port']}")
        print(f"Driver: {status['driver']}")
        print()
    
    while True:
        print("\nOpciones disponibles:")
        print("1. Prueba básica (Hola Mundo)")
        print("2. Prueba de formato (negrita, centrado, etc.)")
        print("3. Imprimir recibo de ejemplo")
        print("4. Imprimir código de barras (texto)")
        print("5. Imprimir imagen BMP")
        print("6. Imprimir imagen con texto")
        print("7. Prueba completa")
        print("8. Estado de la impresora")
        print("9. Salir")
        
        try:
            opcion = input("\nSeleccionar opción (1-9): ").strip()
            
            if opcion == "1":
                print("Imprimiendo prueba básica...")
                printer.print_text(
                    f"HOLA MUNDO\nFecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}\nImpresora: XP-58IIH\nMétodo: RAW USB Directo",
                    align="center",
                    bold=True
                )
                
            elif opcion == "2":
                print("Imprimiendo prueba de formato...")
                printer.print_text("TEXTO NORMAL", cut=False)
                printer.print_text("TEXTO CENTRADO", align="center", cut=False)
                printer.print_text("TEXTO DERECHA", align="right", cut=False)
                printer.print_text("TEXTO NEGRITA", bold=True, cut=False)
                printer.print_text("TEXTO SUBRAYADO", underline=True, cut=False)
                printer.print_text("TEXTO GRANDE", double_height=True, cut=False)
                printer.print_text("TEXTO ANCHO", double_width=True, cut=True)
                
            elif opcion == "3":
                print("Imprimiendo recibo de ejemplo...")
                items = [
                    {"name": "Café", "price": 2.50, "qty": 2},
                    {"name": "Medialunas", "price": 1.20, "qty": 3},
                    {"name": "Jugo Naranja", "price": 3.00, "qty": 1}
                ]
                total = sum(item["price"] * item["qty"] for item in items)
                printer.print_receipt(items, total=total, header="CAFETERIA EJEMPLO")
                
            elif opcion == "4":
                codigo = input("Ingrese el código a imprimir: ").strip()
                if codigo:
                    printer.print_barcode_text(codigo, "CODIGO DE BARRAS")
                
            elif opcion == "5":
                # Buscar archivos BMP en el directorio
                bmp_files = [f for f in os.listdir('.') if f.lower().endswith('.bmp')]
                if not bmp_files:
                    print("No se encontraron archivos BMP en el directorio actual")
                else:
                    print("Archivos BMP disponibles:")
                    for i, file in enumerate(bmp_files, 1):
                        print(f"  {i}. {file}")
                    
                    try:
                        choice = int(input("Seleccione el número del archivo: ")) - 1
                        if 0 <= choice < len(bmp_files):
                            selected_file = bmp_files[choice]
                            print(f"Imprimiendo imagen: {selected_file}")
                            printer.print_image(selected_file)
                        else:
                            print("Selección inválida")
                    except ValueError:
                        print("Por favor ingrese un número válido")
                
            elif opcion == "6":
                # Buscar archivos BMP en el directorio
                bmp_files = [f for f in os.listdir('.') if f.lower().endswith('.bmp')]
                if not bmp_files:
                    print("No se encontraron archivos BMP en el directorio actual")
                else:
                    print("Archivos BMP disponibles:")
                    for i, file in enumerate(bmp_files, 1):
                        print(f"  {i}. {file}")
                    
                    try:
                        choice = int(input("Seleccione el número del archivo: ")) - 1
                        if 0 <= choice < len(bmp_files):
                            selected_file = bmp_files[choice]
                            title = input("Título (opcional): ").strip()
                            footer = input("Pie de página (opcional): ").strip()
                            
                            print(f"Imprimiendo imagen con texto: {selected_file}")
                            printer.print_image_with_text(
                                selected_file, 
                                title if title else "", 
                                footer if footer else ""
                            )
                        else:
                            print("Selección inválida")
                    except ValueError:
                        print("Por favor ingrese un número válido")
                
            elif opcion == "7":
                printer.test_printer()
                
            elif opcion == "8":
                status = printer.get_printer_status()
                if status:
                    print(f"\nEstado de la impresora:")
                    for key, value in status.items():
                        print(f"  {key}: {value}")
                else:
                    print("No se pudo obtener el estado de la impresora")
                    
            elif opcion == "9":
                print("Finalizando programa...")
                break
                
            else:
                print("Opción no válida. Por favor, seleccionar 1-9.")
                
        except KeyboardInterrupt:
            print("\nPrograma interrumpido por el usuario")
            break
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()
