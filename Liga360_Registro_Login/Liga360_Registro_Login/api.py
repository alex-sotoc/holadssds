import requests
BASE='https://rocky-2006.app.n8n.cloud/webhook/liga360'
class APIError(Exception): pass
class AuthError(APIError): pass

def call(method,path,**kwargs):
    try:
        r=requests.request(method,BASE+path,timeout=(5,30),**kwargs)
    except requests.exceptions.Timeout as e: raise APIError('El servidor tardó demasiado. Reintenta o verifica el estado del partido.') from e
    except requests.exceptions.ConnectionError as e: raise APIError('No se pudo conectar a la liga. Revisa Wi-Fi o datos móviles.') from e
    except requests.exceptions.RequestException as e: raise APIError('Error de comunicación con la liga.') from e
    if r.status_code in (401,403): raise AuthError('Clave incorrecta o acceso no autorizado. Verifica la clave administrativa.')
    try: data=r.json()
    except ValueError as e: raise APIError(f'Respuesta inesperada del servidor (HTTP {r.status_code}).') from e
    if not isinstance(data,dict): raise APIError('Formato de respuesta inválido.')
    if not r.ok or data.get('success') is not True: raise APIError(str(data.get('error') or f'Error HTTP {r.status_code}'))
    return data

def get(resource='resumen',**params): return call('GET','/consulta',params={'recurso':resource,**params})

def admin(action, *, credential, **body):
    if not credential: raise AuthError('Inicia sesión para continuar.')
    return call('POST','/admin',headers={'X-Admin-Key':credential},json={'accion':action,**body})
