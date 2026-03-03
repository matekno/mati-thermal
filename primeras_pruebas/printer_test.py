#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Archivo de pruebas para impresora térmica Xprinter XP-58IIH
Soporte para impresión mediante Windows y comandos ESC/POS
Puerto: USB001
Ancho: 58mm
"""

import os
import sys
import serial
import time
from datetime import datetime
import subprocess

# Intentar importar librerías para USB directo
try:
    from escpos.printer import Usb
    from escpos.printer import Win32Raw
    ESCPOS_AVAILABLE = True
except ImportError:
    ESCPOS_AVAILABLE = False
    print("Nota: python-escpos no está instalado. Usar: pip install python-escpos")

try:
    import usb.core
    import usb.util
    USB_AVAILABLE = True
except ImportError:
    USB_AVAILABLE = False

class ThermalPrinter:
    def __init__(self, port="USB001", printer_name="XP-58"):
        self.port = port
        self.printer_name = printer_name
        self.serial_connection = None
        
        # Comandos ESC/POS básicos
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
        
        # Información USB de la impresora Xprinter (confirmada por usuario)
        self.USB_VID = 0x0483  # Vendor ID
        self.USB_PID = 0x070B  # Product ID
        self.USB_DEVICE_ID = "USB\\VID_0483&PID_070B\\A22606A23205"
        self.USBPRINT_ID = "USBPRINT\\UnknownPrinter\\7&32c2c158&0&USB001"
        
    def connect_serial(self, baudrate=9600):
        """Conectar por puerto serie para comandos ESC/POS"""
        try:
            # Intentar diferentes puertos comunes y configuraciones
            ports_to_try = ['COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8']
            baudrates_to_try = [9600, 115200, 38400, 19200, 57600]
            
            print("Intentando conectar por puerto serie...")
            
            for port in ports_to_try:
                for baud in baudrates_to_try:
                    try:
                        print(f"Probando {port} a {baud} baudios...")
                        self.serial_connection = serial.Serial(
                            port=port,
                            baudrate=baud,
                            bytesize=serial.EIGHTBITS,
                            parity=serial.PARITY_NONE,
                            stopbits=serial.STOPBITS_ONE,
                            timeout=2,
                            write_timeout=2
                        )
                        
                        # Probar enviar un comando simple
                        self.serial_connection.write(self.INIT)
                        time.sleep(0.5)
                        
                        print(f"Conexión exitosa en {port} a {baud} baudios")
                        return True
                        
                    except (serial.SerialException, OSError) as e:
                        if self.serial_connection and self.serial_connection.is_open:
                            self.serial_connection.close()
                        continue
                    except Exception as e:
                        if self.serial_connection and self.serial_connection.is_open:
                            self.serial_connection.close()
                        continue
                        
            print("No se pudo conectar a ningún puerto serie")
            print("Nota: Esta impresora usa USB virtual, no puerto serie real")
            return False
            
        except Exception as e:
            print(f"Error al conectar: {e}")
            return False
    
    def connect_usb_direct(self):
        """Conectar directamente por USB usando python-escpos"""
        if not ESCPOS_AVAILABLE:
            print("Error: python-escpos no está disponible")
            print("Instalar con: pip install python-escpos")
            return False
            
        try:
            print(f"Intentando conexión USB directa (VID: 0x{self.USB_VID:04x}, PID: 0x{self.USB_PID:04x})...")
            
            # Intentar crear conexión USB directa
            self.usb_printer = Usb(self.USB_VID, self.USB_PID)
            
            # Probar la conexión enviando un comando de inicialización
            self.usb_printer._raw(self.INIT)
            
            print("Conexión USB directa exitosa")
            return True
            
        except Exception as e:
            print(f"Error en conexión USB directa: {e}")
            print("Posibles causas:")
            print("- La impresora no está encendida")
            print("- Drivers USB no instalados correctamente") 
            print("- VID/PID incorrectos")
            return False
    
    def connect_win32_raw(self):
        """Conectar usando Win32 Raw para envío directo de comandos"""
        if not ESCPOS_AVAILABLE:
            print("Error: python-escpos no está disponible")
            return False
            
        try:
            print(f"Intentando conexión Win32 Raw a impresora '{self.printer_name}'...")
            
            # Crear conexión Win32 Raw
            self.win32_printer = Win32Raw(self.printer_name)
            
            # Probar la conexión
            self.win32_printer._raw(self.INIT)
            
            print("Conexión Win32 Raw exitosa")
            return True
            
        except Exception as e:
            print(f"Error en conexión Win32 Raw: {e}")
            print("Nota: La impresora aparece como 'UnknownPrinter' en Windows")
            print("Esto puede causar problemas de compatibilidad")
            return False
    
    def print_raw_to_usb_device(self, data):
        """Intentar enviar datos directamente al dispositivo USB usando el Device ID"""
        try:
            import win32print
            import win32api
            
            # Intentar abrir la impresora directamente
            printer_handle = win32print.OpenPrinter(self.printer_name)
            
            # Crear un trabajo de impresión
            job_info = win32print.StartDocPrinter(printer_handle, 1, ("Prueba ESC/POS", None, "RAW"))
            
            # Enviar los datos
            win32print.StartPagePrinter(printer_handle)
            win32print.WritePrinter(printer_handle, data)
            win32print.EndPagePrinter(printer_handle)
            
            # Finalizar
            win32print.EndDocPrinter(printer_handle)
            win32print.ClosePrinter(printer_handle)
            
            return True
            
        except ImportError:
            print("Error: pywin32 no está instalado")
            print("Instalar con: pip install pywin32")
            return False
        except Exception as e:
            print(f"Error en impresión directa: {e}")
            return False
    
    def disconnect_serial(self):
        """Desconectar puerto serie"""
        if self.serial_connection and self.serial_connection.is_open:
            self.serial_connection.close()
            print("Conexión serie cerrada")
    
    def send_escpos_command(self, command):
        """Enviar comando ESC/POS por puerto serie"""
        if not self.serial_connection or not self.serial_connection.is_open:
            print("No hay conexión serie activa")
            return False
            
        try:
            self.serial_connection.write(command)
            time.sleep(0.1)  # Pequeña pausa para procesar
            return True
        except Exception as e:
            print(f"Error al enviar comando: {e}")
            return False
    
    def print_text_escpos(self, text):
        """Imprimir texto usando comandos ESC/POS"""
        if isinstance(text, str):
            text = text.encode('utf-8', errors='ignore')
        
        # Inicializar, imprimir texto y alimentar papel
        commands = self.INIT + text + self.FEED
        return self.send_escpos_command(commands)
    
    def print_windows(self, text):
        """Imprimir usando la configuración de Windows"""
        try:
            # Crear archivo temporal
            temp_file = "temp_print.txt"
            with open(temp_file, 'w', encoding='utf-8') as f:
                f.write(text)
            
            # Imprimir usando el nombre específico de la impresora
            print(f"Enviando impresión a: {self.printer_name}")
            result = os.system(f'print /D:"{self.printer_name}" "{temp_file}"')
            
            # Limpiar archivo temporal
            if os.path.exists(temp_file):
                os.remove(temp_file)
            
            if result == 0:
                print("Impresión enviada exitosamente mediante Windows")
                return True
            else:
                print(f"Error en comando de impresión. Código: {result}")
                return False
                
        except Exception as e:
            print(f"Error en impresión Windows: {e}")
            return False
    
    def test_hello_world_windows(self):
        """Prueba básica: Hola Mundo por Windows"""
        print("\n=== PRUEBA: Hola Mundo - Windows ===")
        text = f"""
HOLA MUNDO
Impresora Térmica XP-58IIH
Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}
Puerto: {self.port}
Método: Windows Print

¡Prueba exitosa!
        """
        return self.print_windows(text.strip())
    
    def test_hello_world_escpos(self):
        """Prueba básica: Hola Mundo por ESC/POS"""
        print("\n=== PRUEBA: Hola Mundo - ESC/POS ===")
        
        if not self.connect_serial():
            return False
        
        try:
            # Inicializar impresora
            self.send_escpos_command(self.INIT)
            
            # Título centrado y en negrita
            self.send_escpos_command(self.CENTER + self.BOLD_ON)
            self.print_text_escpos("HOLA MUNDO")
            self.send_escpos_command(self.BOLD_OFF + self.FEED)
            
            # Información alineada a la izquierda
            self.send_escpos_command(self.LEFT)
            self.print_text_escpos("Impresora Térmica XP-58IIH")
            self.print_text_escpos(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
            self.print_text_escpos(f"Puerto: {self.port}")
            self.print_text_escpos("Método: ESC/POS")
            self.print_text_escpos("")
            
            # Mensaje final centrado
            self.send_escpos_command(self.CENTER)
            self.print_text_escpos("¡Prueba exitosa!")
            
            # Alimentar papel y cortar
            self.send_escpos_command(self.FEED + self.FEED + self.CUT)
            
            return True
            
        except Exception as e:
            print(f"Error en prueba ESC/POS: {e}")
            return False
        finally:
            self.disconnect_serial()
    
    def test_formatting_escpos(self):
        """Prueba de formato avanzado con ESC/POS"""
        print("\n=== PRUEBA: Formato Avanzado - ESC/POS ===")
        
        if not self.connect_serial():
            return False
        
        try:
            # Inicializar
            self.send_escpos_command(self.INIT)
            
            # Título
            self.send_escpos_command(self.CENTER + self.BOLD_ON)
            self.print_text_escpos("PRUEBA DE FORMATO")
            self.send_escpos_command(self.BOLD_OFF + self.FEED)
            
            # Texto alineado izquierda
            self.send_escpos_command(self.LEFT)
            self.print_text_escpos("Alineación izquierda")
            
            # Texto centrado
            self.send_escpos_command(self.CENTER)
            self.print_text_escpos("Texto centrado")
            
            # Texto alineado derecha
            self.send_escpos_command(self.RIGHT)
            self.print_text_escpos("Alineación derecha")
            
            # Línea separadora
            self.send_escpos_command(self.LEFT)
            self.print_text_escpos("-" * 32)  # 32 caracteres para 58mm
            
            # Texto en negrita
            self.send_escpos_command(self.BOLD_ON)
            self.print_text_escpos("TEXTO EN NEGRITA")
            self.send_escpos_command(self.BOLD_OFF)
            
            # Finalizar
            self.send_escpos_command(self.FEED + self.FEED + self.CUT)
            
            return True
            
        except Exception as e:
            print(f"Error en prueba de formato: {e}")
            return False
        finally:
            self.disconnect_serial()
    
    def test_hello_world_usb_direct(self):
        """Prueba básica: Hola Mundo por USB directo"""
        print("\n=== PRUEBA: Hola Mundo - USB Directo ===")
        
        if not self.connect_usb_direct():
            return False
        
        try:
            # Inicializar impresora
            self.usb_printer._raw(self.INIT)
            
            # Título centrado y en negrita
            self.usb_printer._raw(self.CENTER + self.BOLD_ON)
            self.usb_printer.text("HOLA MUNDO USB\n")
            self.usb_printer._raw(self.BOLD_OFF)
            
            # Información
            self.usb_printer._raw(self.LEFT)
            self.usb_printer.text("Impresora: XP-58IIH\n")
            self.usb_printer.text(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n")
            self.usb_printer.text("Método: USB Directo\n")
            self.usb_printer.text("VID: 0x0483, PID: 0x070B\n\n")
            
            # Mensaje final centrado
            self.usb_printer._raw(self.CENTER)
            self.usb_printer.text("¡Conexión USB exitosa!\n")
            
            # Cortar papel
            self.usb_printer._raw(self.FEED + self.CUT)
            
            print("Impresión USB directa completada")
            return True
            
        except Exception as e:
            print(f"Error en prueba USB directa: {e}")
            return False
    
    def test_hello_world_win32_raw(self):
        """Prueba básica: Hola Mundo por Win32 Raw"""
        print("\n=== PRUEBA: Hola Mundo - Win32 Raw ===")
        
        if not self.connect_win32_raw():
            return False
        
        try:
            # Inicializar impresora
            self.win32_printer._raw(self.INIT)
            
            # Título centrado y en negrita
            self.win32_printer._raw(self.CENTER + self.BOLD_ON)
            self.win32_printer.text("HOLA MUNDO WIN32\n")
            self.win32_printer._raw(self.BOLD_OFF)
            
            # Información
            self.win32_printer._raw(self.LEFT)
            self.win32_printer.text("Impresora: XP-58IIH\n")
            self.win32_printer.text(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n")
            self.win32_printer.text("Método: Win32 Raw\n")
            self.win32_printer.text(f"Puerto: {self.port}\n\n")
            
            # Mensaje final centrado
            self.win32_printer._raw(self.CENTER)
            self.win32_printer.text("¡Win32 Raw exitoso!\n")
            
            # Cortar papel
            self.win32_printer._raw(self.FEED + self.CUT)
            
            print("Impresión Win32 Raw completada")
            return True
            
        except Exception as e:
            print(f"Error en prueba Win32 Raw: {e}")
            return False
    
    def test_hello_world_raw_usb(self):
        """Prueba básica: Hola Mundo usando impresión RAW directa"""
        print("\n=== PRUEBA: Hola Mundo - RAW USB Directo ===")
        print(f"Device ID: {self.USB_DEVICE_ID}")
        print(f"USBPRINT ID: {self.USBPRINT_ID}")
        
        try:
            # Crear mensaje con comandos ESC/POS
            message = (
                self.INIT +  # Inicializar
                self.CENTER + self.BOLD_ON +  # Centrar y negrita
                b"HOLA MUNDO RAW BITCH\n" +
                self.BOLD_OFF + self.LEFT +  # Quitar negrita y alinear izquierda
                b"Impresora: XP-58IIH\n" +
                f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n".encode('utf-8') +
                b"Metodo: RAW USB Directo\n" +
                f"VID: 0x{self.USB_VID:04x}, PID: 0x{self.USB_PID:04x}\n".encode('utf-8') +
                b"Status: UnknownPrinter\n\n" +
                self.CENTER +  # Centrar
                b"Conexion RAW exitosa!\n" +
                self.FEED + self.FEED + self.CUT  # Alimentar y cortar
            )
            
            # Enviar usando impresión RAW directa
            if self.print_raw_to_usb_device(message):
                print("Impresión RAW USB completada")
                return True
            else:
                print("Error en impresión RAW USB")
                return False
                
        except Exception as e:
            print(f"Error en prueba RAW USB: {e}")
            return False

def diagnosticar_impresora():
    """Función para diagnosticar la conexión de la impresora"""
    print("\n=== DIAGNÓSTICO DE IMPRESORA ===")
    
    # Verificar impresoras instaladas
    print("\n1. Impresoras instaladas en Windows:")
    os.system('wmic printer get name,portname,drivername')
    
    # Verificar puertos disponibles
    print("\n2. Puertos de impresora disponibles:")
    os.system('powershell "Get-PrinterPort | Select-Object Name, Description, PortMonitor"')
    
    # Verificar dispositivos USB
    print("\n3. Dispositivos USB relacionados con impresoras:")
    os.system('powershell "Get-WmiObject -Class Win32_PnPEntity | Where-Object {$_.Name -like \'*USB*\' -and ($_.Name -like \'*print*\' -or $_.DeviceID -like \'*0483*\')} | Select-Object Name, DeviceID, Status"')
    
    # Verificar puertos COM
    print("\n4. Puertos serie disponibles:")
    os.system('powershell "Get-WmiObject -Class Win32_SerialPort | Select-Object DeviceID, Name, Description"')
    
    print("\n=== FIN DIAGNÓSTICO ===")

def main():
    """Función principal para ejecutar las pruebas"""
    print("=== PRUEBAS IMPRESORA TÉRMICA XPRINTER XP-58IIH ===")
    print("Puerto: USB001")
    print("Nombre: XP-58")
    print("Ancho: 58mm")
    print()
    
    printer = ThermalPrinter("USB001", "XP-58")
    
    while True:
        print("\nOpciones disponibles:")
        print("1. Prueba Hola Mundo - Windows (texto plano)")
        print("2. Prueba Hola Mundo - USB Directo (ESC/POS)")
        print("3. Prueba Hola Mundo - Win32 Raw (ESC/POS)")
        print("4. Prueba Hola Mundo - RAW USB Directo (ESC/POS) [RECOMENDADO]")
        print("5. Prueba Hola Mundo - Puerto Serie (ESC/POS) [No recomendado]")
        print("6. Diagnóstico de impresora")
        print("7. Salir")
        
        try:
            opcion = input("\nSeleccionar opción (1-7): ").strip()
            
            if opcion == "1":
                printer.test_hello_world_windows()
            elif opcion == "2":
                printer.test_hello_world_usb_direct()
            elif opcion == "3":
                printer.test_hello_world_win32_raw()
            elif opcion == "4":
                printer.test_hello_world_raw_usb()
            elif opcion == "5":
                print("ADVERTENCIA: Esta impresora no usa puerto serie real")
                printer.test_hello_world_escpos()
            elif opcion == "6":
                diagnosticar_impresora()
            elif opcion == "7":
                print("Finalizando programa...")
                break
            else:
                print("Opción no válida. Por favor, seleccionar 1-7.")
                
        except KeyboardInterrupt:
            print("\nPrograma interrumpido por el usuario")
            break
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()
