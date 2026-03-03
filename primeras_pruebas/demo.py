#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Demo simple para Xprinter XP-58IIH
Pruebas básicas para sistema de cola
"""

import os
from printer import ThermalPrinter


def main():
    """Demo de funcionalidades básicas"""
    print("=== DEMO XPRINTER XP-58IIH ===")
    
    # Crear impresora
    printer = ThermalPrinter()
    
    # Verificar disponibilidad
    if not printer.is_available():
        print("❌ Impresora no disponible")
        print("Verificar que esté encendida y configurada como 'XP-58'")
        return
    
    print("✅ Impresora disponible")
    
    while True:
        print("\nOpciones:")
        print("1. Recordatorio de evento (DEMO)")
        print("2. Imprimir imagen (DEMO)")
        print("3. Texto simple")
        print("4. Imprimir RAW data (DEMO)")
        print("5. Salir")
        
        opcion = input("\nSeleccionar (1-5): ").strip()
        
        if opcion == "1":
            # Demo de recordatorio
            try:
                printer.print_event_reminder(
                    title="REUNIÓN EQUIPO",
                    date="25/10/2024",
                    time="14:30",
                    location="Sala de Conferencias",
                    notes="Traer laptop y documentos\nTema: Planificación Q4"
                )
                print("✅ Recordatorio impreso")
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif opcion == "2":
            # Demo de imagen
            try:
                # Buscar imágenes
                images = [f for f in os.listdir('.') if f.lower().endswith(('.bmp', '.png', '.jpg', '.jpeg'))]
                
                if not images:
                    print("❌ No hay imágenes en el directorio")
                    print("Formatos soportados: BMP, PNG, JPG")
                    continue
                
                print("Imágenes disponibles:")
                for i, img in enumerate(images, 1):
                    print(f"  {i}. {img}")
                
                try:
                    choice = int(input("Seleccionar número: ")) - 1
                    if 0 <= choice < len(images):
                        selected = images[choice]
                        print(f"Imprimiendo {selected}...")
                        printer.print_image(selected)
                        print("✅ Imagen impresa")
                    else:
                        print("❌ Selección inválida")
                except ValueError:
                    print("❌ Ingrese un número válido")
                    
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif opcion == "3":
            # Texto simple
            try:
                texto = input("Texto a imprimir: ").strip()
                if texto:
                    printer.print_text(texto, center=True, bold=True)
                    print("✅ Texto impreso")
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif opcion == "4":
            # Demo de RAW data
            try:
                print("Demo de impresión RAW (datos pre-formateados)")
                
                # Obtener comandos ESC/POS
                cmd = printer.get_escpos_commands()
                
                # Simular datos que vienen de otro sistema
                raw_data = cmd['INIT']  # Inicializar
                raw_data += cmd['CENTER'] + cmd['BOLD_ON'] + cmd['DOUBLE_HEIGHT']
                raw_data += "DATOS RAW\n".encode('utf-8')
                raw_data += cmd['BOLD_OFF'] + cmd['NORMAL_SIZE']
                raw_data += cmd['LEFT']
                raw_data += "Este texto fue generado\n".encode('utf-8')
                raw_data += "en otro sistema y enviado\n".encode('utf-8')
                raw_data += "como datos RAW.\n".encode('utf-8')
                raw_data += cmd['CENTER'] + cmd['BOLD_ON']
                raw_data += "FORMATO EXTERNO\n".encode('utf-8')
                raw_data += cmd['BOLD_OFF']
                raw_data += cmd['FEED'] + cmd['CUT']
                
                # Imprimir usando el endpoint RAW
                printer.print_raw_data(raw_data)
                print("✅ Datos RAW impresos")
                
                # Mostrar ejemplo de uso
                print("\n📋 Ejemplo de uso desde otro sistema:")
                print("raw_data = generate_escpos_data()  # Tu generador")
                print("printer.print_raw_data(raw_data)")
                
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif opcion == "5":
            print("¡Hasta luego!")
            break
        
        else:
            print("❌ Opción inválida")


if __name__ == "__main__":
    main()
