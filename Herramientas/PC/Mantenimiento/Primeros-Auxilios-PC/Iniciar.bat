@echo off
chcp 65001 >nul
:: Solicitar permisos de Administrador automaticamente para DISM, SFC y Punto de Restauracion
net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
cd /d "%~dp0"
python main.py
if errorlevel 1 (
    echo.
    echo [!] No se pudo ejecutar Python. Verifica que Python 3 este instalado en el PATH.
    pause
)
