# Empaquetar RaccForge como `.exe`

## Error «Failed to load Python DLL … python312.dll … No se puede encontrar el módulo»

Este error casi siempre se debe a **una de estas tres causas**:

1. **Compilar/ejecutar dentro de OneDrive** (tu caso). OneDrive deja archivos
   como *«solo en la nube»* y el `.exe` no encuentra `python312.dll` o sus
   dependencias en el disco. La ruta del error apuntaba a `…\build\…`, que es
   la carpeta **temporal** de PyInstaller, no la final.
2. **UPX** comprime `python312.dll` y Windows no puede cargarlo.
3. **Compilación corrupta** por no limpiar restos anteriores.

`build_exe.bat` ya corrige las tres:
- Compila en `%LOCALAPPDATA%\RaccForgeBuild` (**fuera de OneDrive**).
- Usa `--noupx` (sin compresión de DLLs).
- Hace `--clean` y borra `build/`, `dist/` y `*.spec` antes de empezar.
- Copia el resultado a `dist\` y lo **fija en disco** (`attrib +P`) para que
  OneDrive no lo descargue.

## Cómo compilar

### Opción A — carpeta (rápida de iniciar)
```bat
build_exe.bat
```
Ejecutable: `%LOCALAPPDATA%\RaccForgeBuild\dist\RaccForge\RaccForge.exe`
(recomendado) y copia en `dist\RaccForge\RaccForge.exe`.

### Opción B — un solo archivo portable (más a prueba de OneDrive)
```bat
build_exe_onefile.bat
```
Genera un único `RaccForge.exe`. Como no hay carpeta `_internal`, OneDrive no
puede dejar piezas en la nube.

### Opción C — instalador con acceso directo
```bat
build_installer.bat
```
Requiere [Inno Setup](https://jrsoftware.org/isdl.php). Instala en
*Archivos de programa* (fuera de OneDrive) y crea accesos directos en el
Escritorio y el Menú Inicio. **Es la forma más robusta** porque la app queda
instalada fuera de OneDrive.

## Si el error persiste
- Ejecuta el `.exe` desde `%LOCALAPPDATA%\RaccForgeBuild\dist`, **no** desde
  la carpeta de OneDrive.
- Instala el *Microsoft Visual C++ Redistributable* (x64) si tu Windows es
  antiguo: https://aka.ms/vs/17/release/vc_redist.x64.exe
- Asegúrate de compilar con un Python de 64 bits (el de tu venv).
