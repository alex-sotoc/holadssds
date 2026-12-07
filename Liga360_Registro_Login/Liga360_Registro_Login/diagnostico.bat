@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onedir --console --name Liga360DiagnosticoV4 --icon icon.ico --add-data "icon.ico;." --collect-all customtkinter main.py
if errorlevel 1 exit /b 1
 dist\Liga360DiagnosticoV4\Liga360DiagnosticoV4.exe
pause
