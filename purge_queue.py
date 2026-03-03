#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para purgar/eliminar mensajes de la cola AWS SQS
Permite limpiar completamente la cola de trabajos de impresión
"""

import boto3
import json
import time
import sys
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()


class SQSQueueManager:
    """Gestor para purgar y limpiar colas SQS"""
    
    def __init__(self, access_key, secret_key, queue_url, region='us-east-1'):
        """
        Inicializar gestor de cola
        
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
        
        print(f"✅ Conectado a cola SQS")
        print(f"   Cola: {queue_url}")
    
    def get_queue_stats(self):
        """Obtener estadísticas de la cola"""
        try:
            response = self.sqs.get_queue_attributes(
                QueueUrl=self.queue_url,
                AttributeNames=[
                    'ApproximateNumberOfMessages',
                    'ApproximateNumberOfMessagesNotVisible',
                    'ApproximateNumberOfMessagesDelayed'
                ]
            )
            
            attributes = response.get('Attributes', {})
            
            visible = int(attributes.get('ApproximateNumberOfMessages', 0))
            in_flight = int(attributes.get('ApproximateNumberOfMessagesNotVisible', 0))
            delayed = int(attributes.get('ApproximateNumberOfMessagesDelayed', 0))
            
            return {
                'visible': visible,
                'in_flight': in_flight,
                'delayed': delayed,
                'total': visible + in_flight + delayed
            }
        except Exception as e:
            print(f"❌ No se pudo obtener estadísticas: {e}")
            return None
    
    def show_queue_stats(self):
        """Mostrar estadísticas de la cola"""
        print("\n" + "=" * 60)
        print("📊 ESTADÍSTICAS DE LA COLA")
        print("=" * 60)
        
        stats = self.get_queue_stats()
        if stats:
            print(f"   Mensajes disponibles:       {stats['visible']}")
            print(f"   Mensajes en procesamiento:  {stats['in_flight']}")
            print(f"   Mensajes retrasados:        {stats['delayed']}")
            print(f"   TOTAL:                      {stats['total']}")
        
        print("=" * 60)
        return stats
    
    def purge_queue_fast(self):
        """
        Purgar cola usando el método PurgeQueue de AWS
        Más rápido pero solo puede usarse una vez cada 60 segundos
        """
        print("\n🗑️  Purgando cola (método rápido)...")
        print("   ⚠️  Este método elimina TODOS los mensajes instantáneamente")
        print("   ⚠️  Solo puede usarse una vez cada 60 segundos")
        
        confirmacion = input("\n¿Confirma que desea purgar la cola? (escribir 'SI' para confirmar): ")
        
        if confirmacion.upper() != 'SI':
            print("❌ Operación cancelada")
            return False
        
        try:
            self.sqs.purge_queue(QueueUrl=self.queue_url)
            print("✅ Cola purgada exitosamente")
            print("   Los mensajes fueron eliminados")
            print("   Nota: Puede tardar hasta 60 segundos en reflejarse en las estadísticas")
            return True
            
        except self.sqs.exceptions.PurgeQueueInProgress:
            print("❌ Ya hay una purga en progreso")
            print("   Debe esperar 60 segundos desde la última purga")
            return False
            
        except Exception as e:
            print(f"❌ Error al purgar cola: {e}")
            return False
    
    def delete_messages_batch(self, max_messages=None, show_preview=True):
        """
        Eliminar mensajes de la cola manualmente en lotes
        Más lento pero más controlado
        
        Args:
            max_messages: Máximo de mensajes a eliminar (None = todos)
            show_preview: Mostrar preview de los primeros mensajes
        """
        print("\n🗑️  Eliminando mensajes manualmente...")
        
        if max_messages:
            print(f"   Límite: {max_messages} mensajes")
        else:
            print("   Eliminando TODOS los mensajes")
        
        confirmacion = input("\n¿Confirma que desea eliminar los mensajes? (escribir 'SI' para confirmar): ")
        
        if confirmacion.upper() != 'SI':
            print("❌ Operación cancelada")
            return False
        
        deleted_count = 0
        preview_shown = False
        
        try:
            print("\n⏳ Procesando...")
            
            while True:
                # Verificar límite
                if max_messages and deleted_count >= max_messages:
                    print(f"\n✅ Límite alcanzado: {deleted_count} mensajes eliminados")
                    break
                
                # Recibir hasta 10 mensajes (máximo por lote)
                batch_size = min(10, max_messages - deleted_count) if max_messages else 10
                
                response = self.sqs.receive_message(
                    QueueUrl=self.queue_url,
                    MaxNumberOfMessages=batch_size,
                    WaitTimeSeconds=2,
                    VisibilityTimeout=30
                )
                
                messages = response.get('Messages', [])
                
                if not messages:
                    print(f"\n✅ No hay más mensajes. Total eliminado: {deleted_count}")
                    break
                
                # Mostrar preview del primer mensaje si se solicita
                if show_preview and not preview_shown and messages:
                    self._show_message_preview(messages[0])
                    preview_shown = True
                
                # Preparar batch de eliminación
                entries = []
                for i, message in enumerate(messages):
                    entries.append({
                        'Id': str(i),
                        'ReceiptHandle': message['ReceiptHandle']
                    })
                
                # Eliminar mensajes en batch
                delete_response = self.sqs.delete_message_batch(
                    QueueUrl=self.queue_url,
                    Entries=entries
                )
                
                # Contar exitosos y fallidos
                successful = len(delete_response.get('Successful', []))
                failed = len(delete_response.get('Failed', []))
                
                deleted_count += successful
                
                print(f"   Eliminados: {deleted_count} | Fallidos: {failed}", end='\r')
                
                if failed > 0:
                    print(f"\n⚠️  {failed} mensajes fallaron al eliminar")
                    for failure in delete_response.get('Failed', []):
                        print(f"      Error: {failure.get('Message', 'Unknown')}")
                
                # Pequeña pausa para no saturar la API
                time.sleep(0.1)
            
            print(f"\n✅ Operación completada: {deleted_count} mensajes eliminados")
            return True
            
        except Exception as e:
            print(f"\n❌ Error eliminando mensajes: {e}")
            print(f"   Mensajes eliminados hasta el error: {deleted_count}")
            return False
    
    def _show_message_preview(self, message):
        """Mostrar preview de un mensaje"""
        try:
            print("\n" + "-" * 60)
            print("📄 PREVIEW DEL PRIMER MENSAJE:")
            print("-" * 60)
            
            body = json.loads(message['Body'])
            
            print(f"   Job ID:     {body.get('job_id', 'N/A')}")
            print(f"   Tipo:       {body.get('job_type', 'N/A')}")
            print(f"   Prioridad:  {body.get('priority', 'N/A')}")
            print(f"   Timestamp:  {body.get('timestamp', 'N/A')}")
            
            print("-" * 60 + "\n")
            
        except Exception as e:
            print(f"   (No se pudo parsear el mensaje: {e})")


def main():
    """Ejecutar gestor de cola"""
    print("=" * 60)
    print("  GESTOR DE COLA AWS SQS - PURGAR MENSAJES")
    print("=" * 60)
    
    # Configuración AWS
    ACCESS_KEY = os.environ["AWS_ACCESS_KEY"]
    SECRET_KEY = os.environ["AWS_SECRET_KEY"]
    QUEUE_URL = os.environ["SQS_QUEUE_URL"]
    REGION = os.environ.get("AWS_REGION", "us-east-1")

    try:
        # Crear gestor
        manager = SQSQueueManager(ACCESS_KEY, SECRET_KEY, QUEUE_URL, region=REGION)
        
        while True:
            # Mostrar estadísticas
            stats = manager.show_queue_stats()
            
            if stats and stats['total'] == 0:
                print("\n✅ La cola está vacía")
                respuesta = input("\n¿Verificar nuevamente? (s/n): ")
                if not respuesta.lower().startswith('s'):
                    break
                continue
            
            # Menú de opciones
            print("\nOPCIONES:")
            print("1. Purgar cola (método rápido - elimina todo)")
            print("2. Eliminar mensajes manualmente (más controlado)")
            print("3. Eliminar cantidad específica de mensajes")
            print("4. Actualizar estadísticas")
            print("5. Salir")
            
            opcion = input("\nSeleccionar opción (1-5): ").strip()
            
            if opcion == "1":
                manager.purge_queue_fast()
                time.sleep(2)  # Pausa para que el usuario lea el resultado
            
            elif opcion == "2":
                manager.delete_messages_batch()
                time.sleep(2)
            
            elif opcion == "3":
                try:
                    cantidad = int(input("¿Cuántos mensajes eliminar?: ").strip())
                    if cantidad > 0:
                        manager.delete_messages_batch(max_messages=cantidad)
                    else:
                        print("❌ Cantidad inválida")
                except ValueError:
                    print("❌ Por favor, ingresar un número válido")
                time.sleep(2)
            
            elif opcion == "4":
                # Solo actualiza las estadísticas (el loop las muestra automáticamente)
                continue
            
            elif opcion == "5":
                print("\n👋 ¡Hasta luego!")
                break
            
            else:
                print("❌ Opción inválida")
                time.sleep(1)
    
    except KeyboardInterrupt:
        print("\n\n🛑 Operación interrumpida por el usuario")
        sys.exit(0)
    
    except Exception as e:
        print(f"\n❌ Error fatal: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()


