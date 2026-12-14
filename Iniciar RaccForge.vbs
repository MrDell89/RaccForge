' Inicia RaccForge sin mostrar ninguna ventana de terminal.
' Doble clic en este archivo para abrir el programa.
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
baseDir = fso.GetParentFolderName(WScript.ScriptFullName)

' Prioriza el pythonw del entorno virtual .venv si existe
venvPythonw = baseDir & "\.venv\Scripts\pythonw.exe"
If fso.FileExists(venvPythonw) Then
    pythonw = venvPythonw
Else
    pythonw = "pythonw.exe"   ' usa el del PATH
End If

target = baseDir & "\RaccForge.pyw"
shell.CurrentDirectory = baseDir
' 0 = ventana oculta, False = no esperar
shell.Run """" & pythonw & """ """ & target & """", 0, False
