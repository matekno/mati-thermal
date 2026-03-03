# Información de la Impresora Xprinter XP-58IIH

## Configuración Detectada en Windows

### Impresora
- **Nombre**: XP-58
- **Puerto**: USB001 (Puerto de impresora virtual para USB)
- **Driver**: XP-58
- **Estado**: Normal
- **Tipo**: Local
- **Monitor de Puerto**: Dynamic Print Monitor

### Dispositivos USB Detectados (CONFIRMADO)
- **Device ID**: `USBPRINT\UnknownPrinter\7&32c2c158&0&USB001`
- **Dispositivo Principal**: `USB\VID_0483&PID_070B\A22606A23205`
- **VID**: `0x0483` (Vendor ID)
- **PID**: `0x070B` (Product ID)
- **Estado**: Windows reconoce como "UnknownPrinter"
- **Controlador**: usbprint.inf (Microsoft, versión 10.0.19041.6157)

### Puertos Serie Disponibles
- **COM1**: Disponible (9600 baudios, 8 bits de datos, sin paridad)

## Problemas Identificados

1. **Impresora Desconocida**: Windows la reconoce como "UnknownPrinter" en lugar del modelo específico
2. **Driver Genérico**: Usa el driver genérico usbprint.inf de Microsoft en lugar de un driver específico del fabricante
3. **Conexión USB Virtual**: La impresora usa un puerto USB virtual (USB001) que no es un puerto serie real
4. **Compatibilidad**: El estado "UnknownPrinter" puede causar problemas de compatibilidad con comandos ESC/POS

## Métodos de Conexión Posibles

### 1. Impresión por Windows (Básica)
- Usar el comando `print` de Windows con el nombre exacto "XP-58"
- Funciona para texto plano solamente
- No permite comandos ESC/POS avanzados

### 2. Impresión RAW USB Directa (RECOMENDADO)
- Usar win32print para enviar comandos ESC/POS directamente
- Funciona con el Device ID específico detectado
- Permite formato completo (negrita, alineación, corte, etc.)
- Compatible con el estado "UnknownPrinter"

### 3. Comunicación USB Directa
- Usar python-escpos con VID/PID específicos (0x0483/0x070B)
- Comunicación directa por USB sin pasar por Windows
- Puede requerir permisos de administrador

### 4. Win32 Raw (Alternativo)
- Usar python-escpos con Win32Raw
- Envía comandos a través del sistema de impresión de Windows
- Puede tener limitaciones con "UnknownPrinter"

## Próximos Pasos Recomendados

1. **Probar impresión por Windows** primero
2. **Instalar python-escpos** para mejor soporte ESC/POS
3. **Verificar documentación del fabricante** para comandos específicos
4. **Considerar usar win32print** para control más directo

## Comandos de Diagnóstico Útiles

```cmd
# Ver impresoras instaladas
wmic printer list brief

# Ver información detallada de la impresora
powershell "Get-Printer -Name 'XP-58' | Select-Object *"

# Ver puertos de impresora
powershell "Get-PrinterPort | Select-Object Name, Description, PortMonitor"

# Ver dispositivos USB
powershell "Get-WmiObject -Class Win32_PnPEntity | Where-Object {$_.DeviceID -like '*USB*'} | Select-Object Name, DeviceID"
```
