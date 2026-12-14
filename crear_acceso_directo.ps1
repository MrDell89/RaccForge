# Crea un acceso directo a RaccForge en el Escritorio.
# Útil si NO usas el instalador de Inno Setup: apunta al .exe empaquetado
# (dist\RaccForge\RaccForge.exe) o, si no existe, al lanzador sin consola.

$base = Split-Path -Parent $MyInvocation.MyCommand.Definition
$exe  = Join-Path $base "dist\RaccForge\RaccForge.exe"
$icon = Join-Path $base "raccforge\resources\icons\RaccForge.ico"

if (-not (Test-Path $exe)) {
    # Sin ejecutable empaquetado: usar pythonw + el lanzador .pyw
    $pythonw = Join-Path $base ".venv\Scripts\pythonw.exe"
    if (-not (Test-Path $pythonw)) { $pythonw = "pythonw.exe" }
    $target    = $pythonw
    $arguments = '"' + (Join-Path $base "RaccForge.pyw") + '"'
    $workdir   = $base
} else {
    $target    = $exe
    $arguments = ""
    $workdir   = Split-Path -Parent $exe
}

$desktop = [Environment]::GetFolderPath("Desktop")
$lnkPath = Join-Path $desktop "RaccForge.lnk"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($lnkPath)
$shortcut.TargetPath       = $target
$shortcut.Arguments        = $arguments
$shortcut.WorkingDirectory = $workdir
if (Test-Path $icon) { $shortcut.IconLocation = $icon }
$shortcut.Description = "RaccForge - Diseñador visual de interfaces Python"
$shortcut.Save()

Write-Host "Acceso directo creado en: $lnkPath"
