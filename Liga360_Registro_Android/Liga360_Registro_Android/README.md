# LIGA 360 Registro — Android
Aplicación privada de registro de resultados, independiente de LIGA 360 de consulta. Usa los mismos webhooks WF-01 y WF-02. No requiere cambios en Google Sheets ni n8n. No hay claves incluidas: introduce la clave administrativa existente al abrir la app. La clave se conserva en memoria, no en disco.

## Windows: preparar y probar
Extrae el ZIP y abre esta carpeta (la que contiene pyproject.toml) en VS Code.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
flet run src/main.py
```

Usa el mismo entorno Flutter, JDK y Android SDK con el que compilaste la aplicación pública. Si el comando flet no existe, comprueba que el entorno virtual está activo. 

## Compilar APK
```powershell
flet build apk -v
Get-ChildItem build -Recurse -Filter *.apk
```
Comparte únicamente el APK generado; no el ZIP de código. En Android, abre el APK y autoriza la instalación desde la aplicación de archivos si el sistema lo solicita. El paquete com.liga360.registro es diferente de la app pública. No requiere Python ni PowerShell en el teléfono. Necesita internet y la clave de acceso. Conserva la firma para futuras actualizaciones.

## Uso
Inicia sesión. Selecciona un encuentro pendiente. Cambia entre equipos, busca por nombre o dorsal y pulsa +/− para goles, 1ª/2ª para amarillas y TR para roja directa. Pulsa otra vez para deshacer; dos amarillas y roja directa son mutuamente excluyentes. El marcador permanece abajo. Resumen es opcional; Guardar registra directamente sin confirmación adicional. Los borradores son solo respaldo de captura, nunca resultados oficiales. Si falla la red, consulta el estado del encuentro antes de reintentar. Usa un administrador a la vez, como en la versión Windows. No se modifica la política de sanciones ni notificaciones del servidor.

## Verificación
Se comprobó sintaxis Python y lógica de captura local. No se compiló ni se ejecutó la interfaz Flet real en Android en este entorno. Prueba un encuentro pendiente antes de distribuir. Los resultados enviados son reales y modifican los datos del torneo.
