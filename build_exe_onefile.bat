@echo off
setlocal EnableExtensions
chcp 65001 >nul
echo ============================================================
echo   RaccForge - Empaquetado en UN SOLO ARCHIVO (.exe portable)
echo ============================================================
echo   Genera un unico RaccForge.exe. Util si OneDrive te da el
echo   error "Failed to load Python DLL": al ser un solo archivo
echo   no hay carpeta _internal que OneDrive pueda dejar en la nube.
echo.

set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
if exist "venv\Scripts\python.exe"  set "PYTHON=venv\Scripts\python.exe"
echo Usando Python: %PYTHON%

"%PYTHON%" -m pip install --upgrade pip
"%PYTHON%" -m pip install --upgrade pyinstaller PySide6
if errorlevel 1 ( echo [!] Fallo instalando dependencias. & pause & exit /b 1 )

set "BUILDROOT=%LOCALAPPDATA%\RaccForgeBuild"
if exist "%BUILDROOT%" rmdir /s /q "%BUILDROOT%"
if exist "build" rmdir /s /q "build"
if exist "dist"  rmdir /s /q "dist"
if exist "RaccForge.spec" del /q "RaccForge.spec"

"%PYTHON%" -m PyInstaller ^
  --noconfirm --clean --onefile --windowed --noupx ^
  --name RaccForge ^
  --icon "raccforge\resources\icons\RaccForge.ico" ^
  --collect-submodules raccforge ^
  --collect-data raccforge ^
  --add-data "raccforge\resources;raccforge\resources" ^
  --workpath "%BUILDROOT%\work" ^
  --distpath "%BUILDROOT%\dist" ^
  "RaccForge.pyw"

if errorlevel 1 ( echo. & echo [!] La compilacion fallo. & pause & exit /b 1 )

echo.
echo Copiando RaccForge.exe a .\dist ...
if not exist "dist" mkdir "dist"
copy /Y "%BUILDROOT%\dist\RaccForge.exe" "dist\RaccForge.exe" >nul
attrib +P "dist\RaccForge.exe" >nul 2>nul

echo.
echo ============================================================
echo   LISTO - Ejecutable portable de un solo archivo:
echo     %BUILDROOT%\dist\RaccForge.exe   (recomendado, fuera de OneDrive)
echo     dist\RaccForge.exe               (copia en el proyecto)
echo ============================================================
pause
endlocal
