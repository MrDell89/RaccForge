@echo off
REM Inicia RaccForge sin dejar una terminal abierta.
REM Usa pythonw del entorno virtual si existe; si no, el del PATH.
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" "RaccForge.pyw"
) else if exist "venv\Scripts\pythonw.exe" (
    start "" "venv\Scripts\pythonw.exe" "RaccForge.pyw"
) else (
    start "" pythonw "RaccForge.pyw"
)
exit
