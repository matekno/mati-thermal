#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Daemon Consumidor AWS SQS - Impresora Térmica
Procesa trabajos de impresión de forma continua
"""

import boto3
import json
import base64
import time
import signal
import sys
import os
import logging
from datetime import datetime
from dotenv import load_dotenv
from printer import ThermalPrinter

load_dotenv()


# Configurar logging
# Si es ejecutable de PyInstaller, usar la ubicación del .exe
if getattr(sys, 'frozen', False):
    # Ejecutable compilado
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # Ejecutando como script Python
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

LOG_DIR = os.path.join(BASE_DIR, 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'mati_thermal_consumer.log')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)  # También en consola si se ejecuta manualmente
    ]
)
logger = logging.getLogger(__name__)


class ThermalPrinterDaemon:
    """Daemon consumidor de trabajos de impresión desde AWS SQS"""
    
    def __init__(self, access_key, secret_key, queue_url, printer_name="XP-58", region='us-east-1'):
        self.queue_url = queue_url
        self.running = False
        
        # Cliente SQS
        self.sqs = boto3.client(
            'sqs',
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region
        )
        
        # Impresora
        self.printer = ThermalPrinter(printer_name)
        
        # Manejo de señales para parada limpia
        signal.signal(signal.SIGINT, self._stop_daemon)
        signal.signal(signal.SIGTERM, self._stop_daemon)
    
    def _stop_daemon(self, signum, frame):
        """Detener daemon limpiamente"""
        logger.info(f"🛑 Señal {signum} recibida. Deteniendo daemon...")
        self.running = False
    
    def _process_message(self, message):
        """Procesar mensaje de la cola"""
        try:
            # Parsear mensaje
            body = json.loads(message['Body'])
            
            job_id = body.get('job_id', 'unknown')
            job_type = body.get('job_type', 'unknown')
            priority = body.get('priority', 'normal')
            timestamp = body.get('timestamp', '')
            raw_data_b64 = body.get('raw_data', '')
            
            # Log del trabajo
            logger.info(f"📄 Procesando: {job_id}")
            logger.info(f"   Tipo: {job_type} | Prioridad: {priority}")
            logger.info(f"   Timestamp: {timestamp}")
            
            # Validar datos RAW
            if not raw_data_b64:
                raise ValueError("Sin datos RAW en el mensaje")
            
            # Decodificar y enviar a impresora
            raw_data = base64.b64decode(raw_data_b64)
            
            if not self.printer.is_available():
                raise Exception("Impresora no disponible")
            
            self.printer.print_raw(raw_data)
            
            logger.info(f"✅ {job_id} - Impreso correctamente")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error procesando {job_id}: {e}")
            return False
    
    def start(self):
        """Iniciar daemon"""
        logger.info("🚀 Iniciando daemon de impresión térmica...")
        logger.info(f"   Cola: {self.queue_url}")
        logger.info(f"   Impresora: {self.printer.printer_name}")
        logger.info(f"   Log: {LOG_FILE}")
        
        # Verificar impresora al inicio
        if not self.printer.is_available():
            logger.error("❌ Impresora no disponible. Verificar conexión.")
            return
        
        logger.info("✅ Impresora disponible")
        logger.info("🔄 Daemon activo - Esperando trabajos...")
        
        self.running = True
        processed_count = 0
        error_count = 0
        
        while self.running:
            try:
                # Recibir mensajes de SQS (long polling)
                response = self.sqs.receive_message(
                    QueueUrl=self.queue_url,
                    MaxNumberOfMessages=1,
                    WaitTimeSeconds=20,
                    VisibilityTimeout=30
                )
                
                messages = response.get('Messages', [])
                
                if messages:
                    message = messages[0]
                    
                    # Procesar mensaje
                    if self._process_message(message):
                        # Eliminar mensaje si se procesó correctamente
                        self.sqs.delete_message(
                            QueueUrl=self.queue_url,
                            ReceiptHandle=message['ReceiptHandle']
                        )
                        processed_count += 1
                        logger.info("🗑️  Mensaje eliminado de la cola")
                    else:
                        error_count += 1
                        logger.warning("⚠️  Mensaje no eliminado (se reintentará)")
                    
                    logger.info("-" * 50)
                else:
                    # Sin mensajes - mostrar estado cada 60 segundos
                    if processed_count > 0 or error_count > 0:
                        logger.info(f"⏳ Esperando... (Procesados: {processed_count}, Errores: {error_count})")
            
            except KeyboardInterrupt:
                logger.info("\n🛑 Interrupción por teclado")
                break
            
            except Exception as e:
                logger.error(f"❌ Error en bucle principal: {e}")
                error_count += 1
                time.sleep(5)  # Esperar antes de reintentar
        
        logger.info(f"\n📊 Resumen de sesión:")
        logger.info(f"   Mensajes procesados: {processed_count}")
        logger.info(f"   Errores: {error_count}")
        logger.info("👋 Daemon detenido")


def main():
    """Ejecutar daemon"""
    logger.info("=== DAEMON CONSUMIDOR AWS SQS ===")
    
    # Configuración AWS
    ACCESS_KEY = os.environ["AWS_ACCESS_KEY"]
    SECRET_KEY = os.environ["AWS_SECRET_KEY"]
    QUEUE_URL = os.environ["SQS_QUEUE_URL"]
    REGION = os.environ.get("AWS_REGION", "us-east-1")

    try:
        daemon = ThermalPrinterDaemon(ACCESS_KEY, SECRET_KEY, QUEUE_URL, region=REGION)
        daemon.start()
    except Exception as e:
        logger.critical(f"❌ Error fatal: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()