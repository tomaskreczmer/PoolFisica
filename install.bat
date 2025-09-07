@echo off
echo ========================================
echo  Simulador de Pool - Instalacion
echo ========================================
echo.

echo Verificando Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no esta instalado o no esta en el PATH
    echo Por favor instala Python desde https://python.org
    pause
    exit /b 1
)

echo Python encontrado!
python --version

echo.
echo Instalando dependencias...
pip install pygame pymunk

if errorlevel 1 (
    echo.
    echo ERROR: No se pudieron instalar las dependencias
    echo Intentando con --user...
    pip install --user pygame pymunk
)

echo.
echo ========================================
echo  Instalacion completada!
echo ========================================
echo.
echo Para ejecutar el simulador:
echo   python main.py
echo.
pause
