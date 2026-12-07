# LIGA 360 | Aplicación móvil
Flet 1.1.4, la versión que se utilizó para compilar el prototipo. Abrir PowerShell en esta carpeta (donde está pyproject.toml).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\flet.exe run src/main.py
```
La app consulta únicamente el webhook público de LIGA 360. No requiere clave. Las cinco pestañas muestran inicio, partidos, tabla, goleo y sanciones. Actualiza con el botón superior. Guarda una copia local de la última consulta exitosa; si no hay conexión muestra el aviso y la fecha de la copia.

## APK
Mantén Flutter, Java, Android SDK y modo desarrollador ya instalados. Ejecuta desde la raíz:
```powershell
.\.venv\Scripts\flet.exe build apk -v
```
Busca el APK en `build\apk\` (o la ruta indicada por Flet al terminar). Si necesitas localizarlo: `Get-ChildItem build -Recurse -Filter *.apk`.
Copia el APK al teléfono, autoriza la instalación desde esa fuente si Android lo solicita y abre la app. Si una versión anterior tiene otra firma, desinstálala antes (se perderá la caché local). Prueba con Wi-Fi y datos móviles. Si no tienes red, usa el modo avión después de una consulta exitosa.

No se incluye ningún servidor ni credencial de Google. Los workflows deben permanecer publicados y accesibles. Los datos provienen del backend, no de una simulación. La compilación final debe verificarse en Windows y Android.
