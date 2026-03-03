# Sistema de Impresión Térmica + AWS SQS

Sistema completo de impresión térmica Xprinter XP-58IIH con cola de trabajos AWS SQS.

## 🏗️ Arquitectura

```
[Sistema Externo] → [Publisher] → [AWS SQS FIFO] → [Daemon Consumer] → [Impresora Térmica]
```

## 🚀 Instalación

### Desarrollo
```bash
pip install -r requirements.txt
```

### Ejecutable de Producción

Para crear un ejecutable standalone para Windows:

```cmd
pip install pyinstaller
python build_exe.py
cd dist
install_service.bat  # Ejecutar como Administrador
```

Ver **EJECUTABLE.md** para más detalles.

## 📁 Estructura del Proyecto

### Archivos Principales
- **`printer.py`** - Módulo de impresión (RAW + imágenes)
- **`raw_generator.py`** - Generador de comandos ESC/POS
- **`publisher.py`** - Publicador de trabajos a AWS SQS
- **`consumer.py`** - Daemon consumidor de AWS SQS
- **`requirements.txt`** - Dependencias del proyecto

### Archivos de Desarrollo
- **`primeras_pruebas/`** - Archivos de desarrollo y pruebas
  - `demo.py` - Demo local sin AWS
  - `xprinter_optimized.py` - Versión anterior optimizada
  - Imágenes de prueba y documentación técnica

## 🎯 Uso

### 1. Daemon Consumidor (Producción)

```bash
python consumer.py
```

El daemon se ejecuta continuamente esperando trabajos de la cola AWS SQS.

**Logs del daemon:**
```
🚀 Iniciando daemon de impresión térmica...
   Cola: https://sqs.us-east-1.amazonaws.com/ACCOUNT_ID/QUEUE_NAME.fifo
   Impresora: XP-58
✅ Impresora disponible
🔄 Daemon activo - Esperando trabajos...

📄 Procesando: job_20241018_143052_123456
   Tipo: ticket | Prioridad: high
   Timestamp: 2024-10-18T14:30:52.123456
✅ job_20241018_143052_123456 - Impreso correctamente
🗑️  Mensaje eliminado de la cola
```

### 2. Publicador de Trabajos (Pruebas)

```bash
python publisher.py
```

Interfaz interactiva para enviar trabajos de prueba a la cola.

### 3. Purgar Cola SQS

```bash
python purge_queue.py
```

Script para limpiar/vaciar la cola SQS. Ofrece dos métodos:
- **Purga rápida:** Elimina todos los mensajes instantáneamente (limitado a una vez cada 60 segundos)
- **Eliminación manual:** Borra mensajes en lotes de forma controlada
- **Eliminación parcial:** Especificar cantidad exacta de mensajes a eliminar

### 4. Demo Local (Sin AWS)

```bash
python primeras_pruebas/demo.py
```

## 🔧 API de Impresión

### ThermalPrinter

```python
from printer import ThermalPrinter

printer = ThermalPrinter("XP-58")

# Datos RAW (principal)
printer.print_raw(data_bytes)
printer.print_raw_data(raw_data)

# Imágenes
printer.print_image("imagen.bmp")

# Comandos ESC/POS para generadores externos
commands = printer.get_escpos_commands()

# Verificar disponibilidad
if printer.is_available():
    # imprimir...
```

### Generador ESC/POS

```python
from raw_generator import ESCPOSGenerator

generator = ESCPOSGenerator()

# Texto simple
raw_data = generator.generate_simple_text("Hola", center=True, bold=True)

# Ticket formateado
content = [
    {'text': 'EVENTO', 'center': True, 'bold': True, 'large': True},
    "Fecha: 25/10/2024",
    "Hora: 20:00"
]
raw_data = generator.generate_ticket("ENTRADA", content, "Válido por única vez")

# Recibo
items = [
    {'name': 'Producto A', 'price': 15.50},
    {'name': 'Producto B', 'price': 8.25}
]
total = sum(item['price'] for item in items)
raw_data = generator.generate_receipt(items, total)

# Imprimir
printer.print_raw_data(raw_data)
```

### Publicador AWS SQS

```python
from publisher import ThermalPrinterPublisher

publisher = ThermalPrinterPublisher(ACCESS_KEY, SECRET_KEY, QUEUE_URL)

# Enviar texto
publisher.send_text_job("Hola Mundo", center=True, bold=True, priority='high')

# Enviar ticket
publisher.send_ticket_job("ENTRADA", content, "Footer", priority='normal')

# Enviar recibo
publisher.send_receipt_job(items, total, priority='normal')
```

## 📋 Formato de Mensajes SQS

```json
{
    "job_id": "job_20241018_143052_123456",
    "job_type": "text|ticket|receipt|raw",
    "priority": "high|normal|low",
    "timestamp": "2024-10-18T14:30:52.123456",
    "raw_data": "base64_encoded_escpos_data",
    "metadata": {
        "text": "contenido del trabajo",
        "center": true,
        "bold": false
    }
}
```

## ⚙️ Configuración AWS

### Credenciales

Configurar en archivo `.env` (ver `.env.example`):

```env
AWS_ACCESS_KEY=your_access_key_here
AWS_SECRET_KEY=your_secret_key_here
AWS_REGION=us-east-1
SQS_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/ACCOUNT_ID/QUEUE_NAME.fifo
```

### Cola SQS FIFO
- **Orden garantizado** de procesamiento
- **Deduplicación automática** por job_id
- **Long polling** (20 segundos) para eficiencia
- **Visibility timeout** de 30 segundos

## 🖨️ Configuración Impresora

- **Modelo:** Xprinter XP-58IIH
- **Nombre en Windows:** "XP-58"
- **Conexión:** USB
- **Método:** RAW USB Directo ✅
- **Ancho papel:** 58mm (384px máximo)

## 🔍 Solución de Problemas

### Impresora No Disponible
```
❌ Impresora no disponible. Verificar conexión.
```
- Verificar que esté conectada por USB
- Comprobar nombre "XP-58" en Windows
- Verificar drivers instalados

### Error AWS SQS
```
❌ Error en bucle principal: [Error details]
```
- Verificar credenciales AWS
- Comprobar URL de cola
- Verificar conectividad a internet

### Mensaje Malformado
```
❌ Error procesando job_xxx: [Error details]
```
- Verificar formato JSON del mensaje
- Comprobar codificación base64 de datos RAW

## 🚦 Estados del Sistema

### Daemon Activo
- ✅ Impresora disponible
- 🔄 Esperando trabajos
- 📄 Procesando trabajos
- 🗑️ Eliminando mensajes procesados

### Manejo de Errores
- ⚠️ Mensajes no eliminados se reintentarán
- ❌ Errores loggeados con detalles
- 🛑 Parada limpia con Ctrl+C

## 📊 Monitoreo

El daemon muestra logs detallados:
- ID del trabajo
- Tipo y prioridad
- Timestamp de creación
- Estado de procesamiento
- Resumen de sesión al finalizar

## 🔄 Flujo de Trabajo

1. **Sistema externo** genera trabajo de impresión
2. **Publisher** envía trabajo a AWS SQS como datos RAW ESC/POS
3. **Cola FIFO** mantiene orden y evita duplicados
4. **Daemon Consumer** recibe y procesa trabajos continuamente
5. **Impresora térmica** imprime datos RAW directamente
6. **Mensaje eliminado** de la cola al completarse exitosamente