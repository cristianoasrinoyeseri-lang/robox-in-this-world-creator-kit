@echo off
rem Builds "ROBOX IN THIS WORLD Studio.exe" in the kit root with the Visual Studio 2022 Build Tools C# compiler.
cd /d "%~dp0"
set CSC="C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\MSBuild\Current\Bin\Roslyn\csc.exe"
if not exist %CSC% set CSC="C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
set FW=C:\Windows\Microsoft.NET\Framework64\v4.0.30319
%CSC% /nologo /target:winexe /optimize+ /win32icon:app.ico /resource:logo.png,RoboxKitStudio.logo.png /resource:app.ico,RoboxKitStudio.app.ico /out:"..\RoboxKit Studio.exe" /r:%FW%\System.Windows.Forms.dll /r:%FW%\System.Drawing.dll /r:%FW%\System.Web.Extensions.dll /r:%FW%\System.Core.dll RoboxKitStudio.cs Ui.cs
if errorlevel 1 (echo BUILD FAILED & exit /b 1)
echo built: %~dp0..\RoboxKit Studio.exe
