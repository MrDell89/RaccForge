@echo off
REM Construye el .exe y luego el instalador completo.
REM Requiere: PyInstaller (pip) e Inno Setup (https://jrsoftware.org/isdl.php)

echo === Paso 1/2: empaquetando con PyInstaller ===
call build_exe.bat

echo.
echo === Paso 2/2: compilando el instalador con Inno Setup ===
where iscc >nul 2>nul
if %errorlevel%==0 (
    iscc installer.iss
    echo.
    echo Instalador generado en la carpeta: Output\
) else (
    echo [!] No se encontro 'iscc' (Inno Setup Compiler).
    echo     Instala Inno Setup y abre installer.iss manualmente,
    echo     o ejecuta crear_acceso_directo.ps1 para un acceso directo simple:
    echo       powershell -ExecutionPolicy Bypass -File crear_acceso_directo.ps1
)
pause
