#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generador de datos RAW ESC/POS para Xprinter XP-58IIH
Ejemplo de cómo generar comandos en otro sistema
"""

from printer import ThermalPrinter


class ESCPOSGenerator:
    """Generador de comandos ESC/POS para uso externo"""
    
    def __init__(self):
        # Obtener comandos de la impresora
        printer = ThermalPrinter()
        self.cmd = printer.get_escpos_commands()
    
    def generate_ticket(self, title, content, footer=""):
        """Generar ticket con formato"""
        data = self.cmd['INIT']  # Inicializar
        
        # Título grande y centrado
        data += self.cmd['CENTER'] + self.cmd['BOLD_ON'] + self.cmd['DOUBLE_HEIGHT']
        data += f"{title}\n".encode('utf-8')
        data += self.cmd['BOLD_OFF'] + self.cmd['NORMAL_SIZE']
        
        # Separador
        data += self.cmd['LEFT']
        data += ("=" * 32 + "\n").encode('utf-8')
        
        # Contenido
        for line in content:
            if isinstance(line, dict):
                # Línea con formato
                if line.get('center'):
                    data += self.cmd['CENTER']
                else:
                    data += self.cmd['LEFT']
                
                if line.get('bold'):
                    data += self.cmd['BOLD_ON']
                
                if line.get('large'):
                    data += self.cmd['DOUBLE_HEIGHT']
                
                data += f"{line['text']}\n".encode('utf-8')
                
                # Reset formato
                if line.get('bold'):
                    data += self.cmd['BOLD_OFF']
                if line.get('large'):
                    data += self.cmd['NORMAL_SIZE']
            else:
                # Línea simple
                data += self.cmd['LEFT']
                data += f"{line}\n".encode('utf-8')
        
        # Footer
        if footer:
            data += self.cmd['CENTER']
            data += ("=" * 32 + "\n").encode('utf-8')
            data += f"{footer}\n".encode('utf-8')
        
        # Cortar
        data += self.cmd['FEED'] + self.cmd['CUT']
        
        return data
    
    def generate_simple_text(self, text, center=False, bold=False, large=False):
        """Generar texto simple"""
        data = self.cmd['INIT']
        
        if center:
            data += self.cmd['CENTER']
        else:
            data += self.cmd['LEFT']
        
        if large:
            data += self.cmd['DOUBLE_HEIGHT']
        
        if bold:
            data += self.cmd['BOLD_ON']
        
        data += f"{text}\n".encode('utf-8')
        
        if bold:
            data += self.cmd['BOLD_OFF']
        if large:
            data += self.cmd['NORMAL_SIZE']
        
        data += self.cmd['FEED'] + self.cmd['CUT']
        
        return data
    
    def generate_receipt(self, items, total):
        """Generar recibo simple"""
        data = self.cmd['INIT']
        
        # Título
        data += self.cmd['CENTER'] + self.cmd['BOLD_ON']
        data += "RECIBO\n".encode('utf-8')
        data += self.cmd['BOLD_OFF'] + self.cmd['LEFT']
        data += ("=" * 32 + "\n").encode('utf-8')
        
        # Items
        for item in items:
            name = item['name'][:20]  # Truncar si es muy largo
            price = f"${item['price']:.2f}"
            spaces = 32 - len(name) - len(price)
            line = f"{name}{' ' * spaces}{price}\n"
            data += line.encode('utf-8')
        
        # Total
        data += ("-" * 32 + "\n").encode('utf-8')
        data += self.cmd['BOLD_ON']
        total_line = f"TOTAL:{' ' * (32 - 6 - len(f'${total:.2f}'))}${total:.2f}\n"
        data += total_line.encode('utf-8')
        data += self.cmd['BOLD_OFF']
        
        data += self.cmd['FEED'] + self.cmd['CUT']
        
        return data


def main():
    """Demo del generador externo"""
    print("=== GENERADOR RAW ESC/POS ===")
    
    # Crear generador
    generator = ESCPOSGenerator()
    
    # Crear impresora
    printer = ThermalPrinter()
    
    if not printer.is_available():
        print("❌ Impresora no disponible")
        return
    
    print("✅ Generador y impresora listos")
    
    while True:
        print("\nOpciones del generador:")
        print("1. Ticket con formato")
        print("2. Texto simple")
        print("3. Recibo")
        print("4. Salir")
        
        opcion = input("\nSeleccionar (1-4): ").strip()
        
        if opcion == "1":
            # Ticket con formato
            content = [
                {'text': 'EVENTO ESPECIAL', 'center': True, 'bold': True, 'large': True},
                "Fecha: 25/10/2024",
                "Hora: 20:00",
                "Lugar: Auditorio Principal",
                {'text': 'ENTRADA GENERAL', 'center': True, 'bold': True},
                "Presentar en puerta"
            ]
            
            raw_data = generator.generate_ticket(
                title="TICKET",
                content=content,
                footer="Válido por única vez"
            )
            
            printer.print_raw_data(raw_data)
            print("✅ Ticket generado e impreso")
        
        elif opcion == "2":
            texto = input("Texto a generar: ").strip()
            if texto:
                raw_data = generator.generate_simple_text(
                    texto, 
                    center=True, 
                    bold=True, 
                    large=True
                )
                printer.print_raw_data(raw_data)
                print("✅ Texto generado e impreso")
        
        elif opcion == "3":
            items = [
                {'name': 'Producto A', 'price': 15.50},
                {'name': 'Producto B', 'price': 8.25},
                {'name': 'Descuento', 'price': -2.00}
            ]
            total = sum(item['price'] for item in items)
            
            raw_data = generator.generate_receipt(items, total)
            printer.print_raw_data(raw_data)
            print("✅ Recibo generado e impreso")
        
        elif opcion == "4":
            print("¡Hasta luego!")
            break
        
        else:
            print("❌ Opción inválida")


if __name__ == "__main__":
    main()
