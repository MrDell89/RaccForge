; Instalador de RaccForge — Inno Setup
; 1) Ejecuta build_exe.bat para generar dist\RaccForge\
; 2) Abre este archivo con Inno Setup (https://jrsoftware.org/isdl.php) y pulsa Compilar.
; Genera un instalador con accesos directos en el Escritorio y el Menú Inicio.

#define MyAppName "RaccForge"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "RaccForge"
#define MyAppExeName "RaccForge.exe"

[Setup]
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputBaseFilename=RaccForge-Setup-{#MyAppVersion}
SetupIconFile=raccforge\resources\icons\RaccForge.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el Escritorio"; GroupDescription: "Accesos directos:"; Flags: checkedonce

[Files]
; Incluye toda la carpeta generada por PyInstaller (dist\RaccForge\)
Source: "dist\RaccForge\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Desinstalar {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Iniciar {#MyAppName}"; Flags: nowait postinstall skipifsilent
