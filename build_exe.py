#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de compilación para generar ejecutable de consumer.py
Usa PyInstaller para crear un ejecutable standalone
"""

import os
import sys
import time
import shutil
import subprocess
from pathlib import Path


def clean_build_dirs():
    """Limpiar directorios de compilación anteriores"""
    print("🧹 Limpiando directorios de compilación anteriores...")
    
    # Primero detener el ejecutable si está corriendo
    print("   Deteniendo proceso si está activo...")
    subprocess.run(['taskkill', '/F', '/IM', 'MatiThermalConsumer.exe'], 
                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)  # Esperar a que libere archivos
    
    dirs_to_clean = ['build', 'dist', '__pycache__']
    files_to_clean = ['MatiThermalConsumer.spec']
    
    for dir_name in dirs_to_clean:
        if os.path.exists(dir_name):
            try:
                shutil.rmtree(dir_name)
                print(f"   ✓ Eliminado: {dir_name}")
            except PermissionError:
                print(f"   ⚠️  No se pudo eliminar {dir_name} (archivos en uso)")
                print(f"      Por favor, cerrar el ejecutable y ejecutar nuevamente")
                return False
    
    for file_name in files_to_clean:
        if os.path.exists(file_name):
            os.remove(file_name)
            print(f"   ✓ Eliminado: {file_name}")
    
    return True


def build_executable():
    """Compilar consumer.py a ejecutable"""
    print("\n🔨 Compilando consumer.py...")
    
    # Comando PyInstaller
    cmd = [
        'pyinstaller',
        '--onefile',                    # Un solo archivo ejecutable
        '--noconsole',                  # Sin consola (servicio en background)
        '--name', 'MatiThermalConsumer',  # Nombre del ejecutable
        '--icon', 'NONE',               # Sin icono (opcional: agregar uno)
        '--clean',                      # Limpiar caché
        '--noconfirm',                  # No pedir confirmación
        '--add-data', 'printer.py;.',   # Incluir printer.py
        '--hidden-import', 'boto3',     # Importaciones ocultas
        '--hidden-import', 'botocore',
        '--hidden-import', 'win32print',
        '--hidden-import', 'win32api',
        '--hidden-import', 'win32con',
        '--hidden-import', 'pywintypes',
        'consumer.py'
    ]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✅ Compilación exitosa")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error en compilación:")
        print(e.stderr)
        return False


def copy_install_scripts():
    """Copiar scripts de instalación a dist"""
    print("\n📦 Copiando scripts...")
    
    dist_dir = Path('dist')
    
    scripts = ['install_service.bat', 'uninstall_service.bat']
    
    for script in scripts:
        if os.path.exists(script):
            shutil.copy(script, dist_dir)
            print(f"   ✓ Copiado: {script}")
    
    return True


def main():
    """Ejecutar proceso de compilación"""
    print("=" * 60)
    print("  COMPILACIÓN DE MATI THERMAL CONSUMER")
    print("=" * 60)
    
    # Verificar que estamos en el directorio correcto
    if not os.path.exists('consumer.py'):
        print("❌ Error: consumer.py no encontrado")
        print("   Ejecutar este script desde el directorio raíz del proyecto")
        sys.exit(1)
    
    # Verificar PyInstaller
    try:
        subprocess.run(['pyinstaller', '--version'], 
                      capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ PyInstaller no está instalado")
        print("   Ejecutar: pip install pyinstaller")
        sys.exit(1)
    
    # Proceso de compilación
    if not clean_build_dirs():
        print("\n❌ No se pudo limpiar directorios")
        sys.exit(1)
    
    if not build_executable():
        print("\n❌ Compilación fallida")
        sys.exit(1)
    
    copy_install_scripts()
    
    print("\n" + "=" * 60)
    print("✅ COMPILACIÓN COMPLETADA")
    print("=" * 60)
    print("\nArchivos generados en: dist/")
    print("  - MatiThermalConsumer.exe")
    print("  - install_service.bat")
    print("  - uninstall_service.bat")
    print("\nPara instalar como servicio:")
    print("  cd dist")
    print("  install_service.bat  (como Administrador)")


if __name__ == '__main__':
    main()

