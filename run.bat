@echo off
echo ========================================
echo  🎱 Simulador de Pool - Iniciando...
echo ========================================
echo.

if not exist "main.py" (
    echo ERROR: main.py no encontrado
    echo Asegurate de estar en el directorio correcto
    pause
    exit /b 1
)

echo Ejecutando simulador...
python main.py

echo.
echo Simulador cerrado.
pause
