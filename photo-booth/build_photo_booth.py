#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de compilacion para generar TresanimPhotoBooth.exe
Usa PyInstaller para crear un ejecutable standalone con frontend incluido.
"""

import os
import sys
import time
import shutil
import subprocess
from pathlib import Path


def clean_build_dirs():
    print("Limpiando directorios de compilacion anteriores...")

    print("   Deteniendo proceso si esta activo...")
    subprocess.run(['taskkill', '/F', '/IM', 'TresanimPhotoBooth.exe'],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)

    dirs_to_clean = ['build', 'dist', '__pycache__']
    files_to_clean = ['TresanimPhotoBooth.spec']

    for d in dirs_to_clean:
        if os.path.exists(d):
            try:
                shutil.rmtree(d)
                print(f"   Eliminado: {d}")
            except PermissionError:
                print(f"   No se pudo eliminar {d} (archivos en uso)")
                print(f"      Por favor, cerrar el ejecutable y ejecutar nuevamente")
                return False

    for f in files_to_clean:
        if os.path.exists(f):
            os.remove(f)
            print(f"   Eliminado: {f}")

    return True


def build_executable():
    print("\nCompilando app.py...")

    # Incluir printer.py del directorio padre
    parent_printer = str(Path('..') / 'printer.py')

    cmd = [
        'pyinstaller',
        '--onefile',                        # Un solo archivo ejecutable
        '--noconsole',                      # Sin consola (tiene GUI tkinter)
        '--name', 'TresanimPhotoBooth',         # Nombre del ejecutable
        '--icon', 'NONE',
        '--clean',
        '--noconfirm',
        '--add-data', 'static;static',      # Incluir carpeta static/
        '--add-data', f'{parent_printer};.',  # Incluir printer.py del padre
        '--paths', '..',                    # Para que PyInstaller encuentre printer.py
        '--hidden-import', 'printer',       # Bundlear printer como modulo
        '--hidden-import', 'win32print',
        '--hidden-import', 'win32api',
        '--hidden-import', 'win32con',
        '--hidden-import', 'pywintypes',
        '--hidden-import', 'flask',
        '--hidden-import', 'PIL',
        '--hidden-import', 'PIL.Image',
        '--hidden-import', 'PIL.ImageOps',
        '--hidden-import', 'PIL.ImageEnhance',
        '--hidden-import', 'PIL.ImageFilter',
        '--hidden-import', 'PIL.ImageTk',
        '--hidden-import', 'numpy',
        '--hidden-import', 'qrcode',
        '--hidden-import', 'qrcode.image.pil',
        'app.py',
    ]

    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("Compilacion exitosa")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error en compilacion:")
        print(e.stderr)
        return False


def main():
    print("=" * 50)
    print("  COMPILACION MATI PHOTO BOOTH")
    print("=" * 50)

    # Verificar que estamos en el directorio correcto
    if not os.path.exists('app.py'):
        print("Error: app.py no encontrado")
        print("   Ejecutar este script desde el directorio photo-booth/")
        sys.exit(1)

    # Verificar PyInstaller
    try:
        subprocess.run(['pyinstaller', '--version'], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("PyInstaller no esta instalado")
        print("   Ejecutar: pip install pyinstaller")
        sys.exit(1)

    if not clean_build_dirs():
        print("\nNo se pudo limpiar directorios")
        sys.exit(1)

    if not build_executable():
        print("\nCompilacion fallida")
        sys.exit(1)

    print("\n" + "=" * 50)
    print("COMPILACION COMPLETADA")
    print("=" * 50)
    print("\nEjecutable generado en: dist/TresanimPhotoBooth.exe")
    print("\nPara ejecutar:")
    print("  dist\\TresanimPhotoBooth.exe")
    print("\nAbrir la URL que muestra en consola desde el celular.")


if __name__ == '__main__':
    main()
