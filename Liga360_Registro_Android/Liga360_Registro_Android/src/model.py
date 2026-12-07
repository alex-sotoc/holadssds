"""Reglas de captura; el servidor conserva la autoridad definitiva."""
def change(v, action):
    g,y,r=v
    if action=='plus': g=min(99,g+1)
    elif action=='minus': g=max(0,g-1)
    elif action=='yellow1': y=0 if y==1 else 1
    elif action=='yellow2' and not r: y=1 if y==2 else 2
    elif action=='red' and y!=2: r=1-r
    return [g,y,r]

def valid(v):
    return isinstance(v,list) and len(v)==3 and all(type(x)==int and 0<=x<=limit for x,limit in zip(v,(99,2,1))) and not(v[1]==2 and v[2])

def payload(match,players,values):
    totals=[0,0]; inc=[]
    for p in players:
        v=values[p['id_jugador']]
        if not valid(v) or (p['suspendido'] and any(v)): raise ValueError('Incidencia inválida o jugador suspendido.')
        if p['id_equipo'] not in (match['local'],match['visitante']): raise ValueError('Jugador de otro equipo.')
        totals[int(p['id_equipo']==match['visitante'])]+=v[0]
        if any(v): inc.append(dict(id_jugador=p['id_jugador'],goles=v[0],amarillas=v[1],roja_directa=v[2]))
    if max(totals)>99: raise ValueError('Máximo 99 goles por equipo.')
    return dict(id_partido=match['id_partido'],goles_local=totals[0],goles_visitante=totals[1],incidencias=inc)
