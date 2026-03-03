# Crear Ejecutable y Auto-inicio en Windows

## Compilar Ejecutable

```cmd
pip install pyinstaller
python build_exe.py
```

El ejecutable se genera en `dist/MatiThermalConsumer.exe`

## Instalar como Servicio de Auto-inicio

```cmd
cd dist
install_service.bat  # Ejecutar como Administrador
```

El servicio se iniciará automáticamente al encender Windows.

## Gestionar Servicio

```cmd
# Iniciar manualmente
schtasks /Run /TN "MatiThermalConsumer"

# Detener
taskkill /F /IM MatiThermalConsumer.exe

# Desinstalar
uninstall_service.bat  # Como Administrador
```

## Ver Logs

El servicio guarda logs en la carpeta donde está el ejecutable:
```
dist/logs/mati_thermal_consumer.log
```

Para ver logs en tiempo real con PowerShell:
```powershell
cd dist
Get-Content logs\mati_thermal_consumer.log -Wait -Tail 50
```

O simplemente abrir el archivo con cualquier editor de texto.

## Notas

- El ejecutable incluye `printer.py` y todas las dependencias
- No requiere Python instalado en la PC donde se ejecuta
- Las credenciales AWS están embebidas en el ejecutable
- La impresora XP-58 debe estar conectada y configurada
- Corre en segundo plano (sin ventana de consola)
- Logs guardados automáticamente en carpeta `logs/`

