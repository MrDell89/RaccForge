@echo off
setlocal EnableExtensions
chcp 65001 >nul
echo ============================================================
echo   RaccForge - Empaquetado con PyInstaller
echo ============================================================

REM --- 1) Elegir el Python correcto (venv si existe) ----------------------
set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
if exist "venv\Scripts\python.exe"  set "PYTHON=venv\Scripts\python.exe"
echo Usando Python: %PYTHON%

REM --- 2) Asegurar dependencias ------------------------------------------
"%PYTHON%" -m pip install --upgrade pip
"%PYTHON%" -m pip install --upgrade pyinstaller PySide6
if errorlevel 1 (
    echo [!] No se pudieron instalar las dependencias. Revisa tu conexion/venv.
    pause & exit /b 1
)

REM --- 3) Compilar FUERA de OneDrive ------------------------------------
REM   Compilar dentro de OneDrive provoca el error "Failed to load Python DLL"
REM   porque OneDrive deja los .dll como "solo en la nube". Construimos en una
REM   carpeta local y luego copiamos el resultado de vuelta (fijado en disco).
set "BUILDROOT=%LOCALAPPDATA%\RaccForgeBuild"
set "WORKPATH=%BUILDROOT%\work"
set "DISTPATH=%BUILDROOT%\dist"

echo.
echo Limpiando compilaciones anteriores...
if exist "%BUILDROOT%" rmdir /s /q "%BUILDROOT%"
if exist "build" rmdir /s /q "build"
if exist "dist"  rmdir /s /q "dist"
if exist "RaccForge.spec" del /q "RaccForge.spec"

echo.
echo Compilando (esto puede tardar un par de minutos)...
"%PYTHON%" -m PyInstaller ^
  --noconfirm --clean --windowed --noupx ^
  --name RaccForge ^
  --icon "raccforge\resources\icons\RaccForge.ico" ^
  --collect-submodules raccforge ^
  --collect-data raccforge ^
  --add-data "raccforge\resources;raccforge\resources" ^
  --workpath "%WORKPATH%" ^
  --distpath "%DISTPATH%" ^
  "RaccForge.pyw"

if errorlevel 1 (
    echo.
    echo [!] La compilacion fallo. Revisa los mensajes de arriba.
    pause & exit /b 1
)

REM --- 4) Copiar el resultado de vuelta al proyecto para el instalador ----
echo.
echo Copiando resultado a .\dist\RaccForge ...
robocopy "%DISTPATH%\RaccForge" "dist\RaccForge" /E /NFL /NDL /NJH /NJS /NC /NS >nul

REM --- 5) Fijar los archivos en disco (evita que OneDrive los descargue) --
attrib +P /s /d "dist\RaccForge\*" >nul 2>nul

echo.
echo ============================================================
echo   LISTO
echo ------------------------------------------------------------
echo   Version recomendada (fuera de OneDrive, mas estable):
echo     %DISTPATH%\RaccForge\RaccForge.exe
echo.
echo   Copia tambien en el proyecto (para el instalador):
echo     dist\RaccForge\RaccForge.exe
echo.
echo   Si al ejecutar sale "Failed to load Python DLL":
echo     - Ejecuta la version de %LOCALAPPDATA%\RaccForgeBuild\dist
echo     - O usa el instalador (build_installer.bat) que lo instala
echo       en Archivos de programa, fuera de OneDrive.
echo ============================================================
pause
endlocal
