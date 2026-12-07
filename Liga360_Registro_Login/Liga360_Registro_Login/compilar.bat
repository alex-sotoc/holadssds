@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Primero crea .venv e instala requirements.txt.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onedir --windowed --name Liga360Registro --icon icon.ico --add-data "icon.ico;." --collect-all customtkinter main.py
if errorlevel 1 (
  echo Error de compilacion. Revisa el mensaje anterior.
  pause
  exit /b 1
)
echo Ejecutable: dist\Liga360Registro\Liga360Registro.exe
pause
