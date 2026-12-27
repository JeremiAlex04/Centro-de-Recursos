# Primeros Auxilios para PC Windows

Herramienta de terminal en Python (sin dependencias externas, 100% offline) para atender equipos Windows lentos o con errores de sistema.

## Qué hace
1. Genera la ficha técnica rápida del equipo (CPU, RAM, Windows y espacio libre en `C:`).
2. Crea un **punto de restauración** antes de hacer cambios.
3. Revisa la **salud S.M.A.R.T.** de los discos físicos.
4. Ejecuta **limpieza segura de temporales** (`%TEMP%` y `C:\Windows\Temp`).
5. Repara archivos e imagen de Windows con **`DISM /RestoreHealth`** y **`sfc /scannow`**.
6. Guarda un informe `.txt` en `reports/` y una copia automática en **`Descargas` / `Downloads`**.

## Uso
Haz doble clic en `Iniciar.bat` (solicita permisos de Administrador automáticamente) o ejecuta en terminal como Administrador:

```powershell
python Herramientas/PC/Mantenimiento/Primeros-Auxilios-PC/main.py
```
