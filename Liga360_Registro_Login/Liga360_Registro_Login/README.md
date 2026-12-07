# LIGA 360 — Registro de partidos

## Instalación (solo para compilar)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Introduce la clave existente de Header Auth de WF-01. Se verifica con validar_acceso y se conserva únicamente en memoria hasta cerrar sesión o salir. No requiere variables de entorno ni cambios en n8n. La aplicación ignora cualquier variable LIGA360_ADMIN_KEY anterior. El acceso es una clave compartida, no cuentas individuales.

Selecciona un partido, captura incidencias y pulsa Guardar. El guardado es real y directo; los borradores locales solo conservan trabajo pendiente. Si hay un fallo de comunicación verifica el estado antes de repetir. Usa un administrador a la vez.

## EXE
```powershell
.\compilar.bat
.\dist\Liga360Registro\Liga360Registro.exe
```
Distribuye toda la carpeta dist/Liga360Registro (incluyendo _internal). Los destinatarios no necesitan Python ni PowerShell: solo abrir el EXE e introducir la clave autorizada.
