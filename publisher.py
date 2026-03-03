#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Publicador de mensajes ESC/POS a AWS SQS
Para enviar trabajos de impresión a la cola
"""

import boto3
import json
import base64
import os
from datetime import datetime
from dotenv import load_dotenv
from raw_generator import ESCPOSGenerator

load_dotenv()


class ThermalPrinterPublisher:
    """Publicador de trabajos de impresión a AWS SQS"""
    
    def __init__(self, access_key, secret_key, queue_url, region='us-east-1'):
        """
        Inicializar publicador
        
        Args:
            access_key: AWS Access Key ID
            secret_key: AWS Secret Access Key
            queue_url: URL de la cola SQS
            region: Región AWS (default: us-east-1)
        """
        self.queue_url = queue_url
        
        # Configurar cliente SQS
        self.sqs = boto3.client(
            'sqs',
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region
        )
        
        # Generador de comandos ESC/POS
        self.generator = ESCPOSGenerator()
    
    def send_print_job(self, job_type, job_data, priority='normal'):
        """
        Enviar trabajo de impresión a la cola
        
        Args:
            job_type: Tipo de trabajo ('text', 'ticket', 'receipt', 'raw')
            job_data: Datos del trabajo
            priority: Prioridad ('high', 'normal', 'low')
        
        Returns:
            dict: Respuesta de SQS con MessageId
        """
        try:
            # Generar datos RAW según el tipo
            if job_type == 'text':
                raw_data = self.generator.generate_simple_text(
                    text=job_data.get('text', ''),
                    center=job_data.get('center', False),
                    bold=job_data.get('bold', False),
                    large=job_data.get('large', False)
                )
            elif job_type == 'ticket':
                raw_data = self.generator.generate_ticket(
                    title=job_data.get('title', 'TICKET'),
                    content=job_data.get('content', []),
                    footer=job_data.get('footer', '')
                )
            elif job_type == 'receipt':
                raw_data = self.generator.generate_receipt(
                    items=job_data.get('items', []),
                    total=job_data.get('total', 0)
                )
            elif job_type == 'raw':
                raw_data = job_data.get('raw_data', b'')
            else:
                raise ValueError(f"Tipo de trabajo no válido: {job_type}")
            
            # Codificar datos RAW en base64 para JSON
            raw_data_b64 = base64.b64encode(raw_data).decode('utf-8')
            
            # Crear mensaje
            message = {
                'job_id': f"job_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
                'job_type': job_type,
                'priority': priority,
                'timestamp': datetime.now().isoformat(),
                'raw_data': raw_data_b64,
                'metadata': job_data
            }
            
            # Enviar a SQS
            response = self.sqs.send_message(
                QueueUrl=self.queue_url,
                MessageBody=json.dumps(message, ensure_ascii=False),
                MessageGroupId='thermal_printer_jobs',  # Para cola FIFO
                MessageDeduplicationId=message['job_id']  # Para evitar duplicados
            )
            
            print(f"✅ Trabajo enviado: {message['job_id']}")
            print(f"   MessageId: {response['MessageId']}")
            
            return response
            
        except Exception as e:
            print(f"❌ Error enviando trabajo: {e}")
            raise
    
    def send_text_job(self, text, center=False, bold=False, large=False, priority='normal'):
        """Enviar trabajo de texto simple"""
        job_data = {
            'text': text,
            'center': center,
            'bold': bold,
            'large': large
        }
        return self.send_print_job('text', job_data, priority)
    
    def send_ticket_job(self, title, content, footer="", priority='normal'):
        """Enviar trabajo de ticket"""
        job_data = {
            'title': title,
            'content': content,
            'footer': footer
        }
        return self.send_print_job('ticket', job_data, priority)
    
    def send_receipt_job(self, items, total, priority='normal'):
        """Enviar trabajo de recibo"""
        job_data = {
            'items': items,
            'total': total
        }
        return self.send_print_job('receipt', job_data, priority)


def main():
    """Demo del publicador"""
    print("=== PUBLICADOR AWS SQS - IMPRESORA TÉRMICA ===")
    
    # Configuración AWS
    ACCESS_KEY = os.environ["AWS_ACCESS_KEY"]
    SECRET_KEY = os.environ["AWS_SECRET_KEY"]
    QUEUE_URL = os.environ["SQS_QUEUE_URL"]
    REGION = os.environ.get("AWS_REGION", "us-east-1")

    try:
        # Crear publicador
        publisher = ThermalPrinterPublisher(ACCESS_KEY, SECRET_KEY, QUEUE_URL, region=REGION)
        print("✅ Publicador configurado correctamente")
        
        while True:
            print("\nOpciones del publicador:")
            print("1. Enviar texto simple")
            print("2. Enviar ticket")
            print("3. Enviar recibo")
            print("4. Salir")
            
            opcion = input("\nSeleccionar (1-4): ").strip()
            
            if opcion == "1":
                texto = input("Texto a imprimir: ").strip()
                if texto:
                    center = input("¿Centrar? (s/n): ").lower().startswith('s')
                    bold = input("¿Negrita? (s/n): ").lower().startswith('s')
                    large = input("¿Tamaño grande? (s/n): ").lower().startswith('s')
                    
                    publisher.send_text_job(texto, center, bold, large)
            
            elif opcion == "2":
                titulo = input("Título del ticket: ").strip() or "TICKET"
                
                # Contenido predefinido para demo
                content = [
                    {'text': 'EVENTO ESPECIAL', 'center': True, 'bold': True, 'large': True},
                    "Fecha: 25/10/2024",
                    "Hora: 20:00",
                    "Lugar: Auditorio Principal",
                    {'text': 'ENTRADA GENERAL', 'center': True, 'bold': True},
                    "Presentar en puerta"
                ]
                
                footer = input("Footer (opcional): ").strip()
                
                publisher.send_ticket_job(titulo, content, footer)
            
            elif opcion == "3":
                # Recibo predefinido para demo
                items = [
                    {'name': 'Producto A', 'price': 15.50},
                    {'name': 'Producto B', 'price': 8.25},
                    {'name': 'Descuento', 'price': -2.00}
                ]
                total = sum(item['price'] for item in items)
                
                publisher.send_receipt_job(items, total)
            
            elif opcion == "4":
                print("¡Hasta luego!")
                break
            
            else:
                print("❌ Opción inválida")
    
    except Exception as e:
        print(f"❌ Error en publicador: {e}")


if __name__ == "__main__":
    main()
