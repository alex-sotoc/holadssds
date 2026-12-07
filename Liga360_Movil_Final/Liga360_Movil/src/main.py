import flet as ft
import asyncio, json, os
from pathlib import Path
from api import get
BG='#10151B'; PANEL='#1B242D'; LINE='#303C48'; INK='#F4F7FA'; MUTED='#A9B6C3'; GREEN='#C9F779'; YELLOW='#F0C657'; RED='#FF9292'

def main(page:ft.Page):
    page.title='LIGA 360';page.theme_mode=ft.ThemeMode.DARK;page.bgcolor=BG;page.padding=0
    cache=Path(os.environ.get('FLET_APP_STORAGE_DATA') or (Path.home()/'.liga360'))/'resumen.json'
    state={'data':{},'tab':0,'filter':'Próximos','loading':False,'error':'','stale':False}
    try:
        d=json.loads(cache.read_text(encoding='utf8'))
        if d.get('success') is True:state.update(data=d,stale=True)
    except (OSError,ValueError,TypeError,AttributeError):pass
    def txt(s,size=14,color=INK,bold=False,**kw):return ft.Text(str(s),size=size,color=color,weight=ft.FontWeight.BOLD if bold else ft.FontWeight.NORMAL,**kw)
    def row(*c,**kw):return ft.Row(controls=list(c),**kw)
    def col(*c,**kw):return ft.Column(controls=list(c),**kw)
    def panel(c,p=14,color=PANEL):return ft.Container(content=c,bgcolor=color,border_radius=18,padding=p)
    def data(k):return state['data'].get(k,[])
    def team(t):return next((x for x in data('equipos') if x['id_equipo']==t),{'nombre':t,'abreviatura':t,'color':'#506075'})
    def badge(t,size=42):
        x=team(t);return ft.Container(width=size,height=size,bgcolor=x['color'],border_radius=12,alignment=ft.Alignment(0,0),content=txt(x['abreviatura'],max(9,size*.29),INK,True))
    def heading(s,sub):return col(txt(s,26,INK,True),txt(sub,12,MUTED),spacing=4)
    def pill(s,selected,fn):return ft.Container(bgcolor=GREEN if selected else PANEL,border_radius=20,padding=11,on_click=fn,content=txt(s,12,BG if selected else MUTED,True))
    def change_filter(s):state['filter']=s;render()
    def match_card(m):
        done=m['estado']=='FINALIZADO'
        def club(t):return col(badge(t),txt(team(t)['nombre'],12,text_align=ft.TextAlign.CENTER),expand=True,horizontal_alignment=ft.CrossAxisAlignment.CENTER,spacing=6)
        return panel(col(txt(f"JORNADA {m['numero']}  ·  {m['fecha']}",10,MUTED,True,text_align=ft.TextAlign.CENTER),row(club(m['local']),col(txt(f"{m['goles_local']} – {m['goles_visitante']}" if done else m['hora_inicio'],25,INK,True),txt('FINALIZADO' if done else 'PROGRAMADO',10,GREEN if done else MUTED),horizontal_alignment=ft.CrossAxisAlignment.CENTER,spacing=4),club(m['visitante']),alignment=ft.MainAxisAlignment.SPACE_BETWEEN),horizontal_alignment=ft.CrossAxisAlignment.CENTER,spacing=12))
    def home():
        j=state['data'].get('jornada_actual');js=data('jornadas');closed=sum(x['estado']=='FINALIZADA' for x in js);finished=[x for x in data('partidos') if x['estado']=='FINALIZADO'];pending=[x for x in data('partidos') if x['estado']!='FINALIZADO' and str(x['numero'])==str(j)]
        out=[panel(col(txt('FÚTBOL AMATEUR  /  TEMPORADA',10,'#354927',True),txt('Toda la emoción del fútbol.',25,BG,True),txt(f"{len(data('equipos'))} equipos · {len(js)} jornadas · Una liga",13,'#354927'),ft.ProgressBar(value=closed/max(1,len(js)),color='#233A20',bgcolor='#A7CB69'),txt(f'Jornada {j} de {len(js)}' if j is not None else 'Torneo finalizado',12,'#354927',True),spacing=10),17,GREEN),txt('Últimos resultados',19,INK,True)]
        out.extend(match_card(m) for m in finished[-2:][::-1]);out.append(txt('Clasificación',19,INK,True));out.append(panel(col(*[row(txt(i+1,13,MUTED),badge(t['id_equipo'],30),txt(t['nombre'],13,expand=True),txt(f"{t['PTS']} pts",14,GREEN,True)) for i,t in enumerate(data('posiciones')[:3])],spacing=12)));out.append(txt('Próximo encuentro',19,INK,True));out.extend(match_card(m) for m in pending[:1]);return out
    def fixtures():
        matches=data('partidos');f=state['filter'];j=state['data'].get('jornada_actual');items=[m for m in matches if m['estado']!='FINALIZADO' and str(m['numero'])==str(j)] if f=='Próximos' else [m for m in matches if m['estado']=='FINALIZADO'][::-1] if f=='Resultados' else matches
        return [heading('Partidos','Calendario y resultados del torneo'),row(*[pill(s,f==s,lambda e,s=s:change_filter(s)) for s in ['Próximos','Resultados','Todos']],spacing=6),*[match_card(m) for m in items],*([panel(txt('No hay partidos en esta sección.',13,MUTED))] if not items else [])]
    def standings():
        def cell(s,w,c=MUTED,b=False):return ft.Container(width=w,content=txt(s,11,c,b,text_align=ft.TextAlign.RIGHT))
        items=[row(ft.Container(width=18,content=txt('#',11,MUTED)),ft.Container(expand=True,content=txt('CLUB',11,MUTED)),*[cell(s,25) for s in ['PJ','DG','PTS']],spacing=5),ft.Divider(color=LINE,height=10)]
        for t in data('posiciones'):
            items.extend([row(ft.Container(width=18,content=txt(t['posicion'],12,GREEN if int(t['posicion'])<=3 else MUTED,True)),badge(t['id_equipo'],28),txt(t['nombre'],12,expand=True),cell(t['PJ'],25,INK),cell(f"{int(t['DG']):+}",25,INK),cell(t['PTS'],25,GREEN,True),spacing=5),row(txt(f"G {t['PG']}   E {t['PE']}   P {t['PP']}   GF {t['GF']}   GC {t['GC']}",10,MUTED),alignment=ft.MainAxisAlignment.END),ft.Divider(color=LINE,height=10)])
        return [heading('Posiciones','Clasificación oficial de la liga'),panel(col(*items,spacing=4),12),txt('PJ: jugados · DG: diferencia de goles · PTS: puntos',11,MUTED)]
    def scorers():
        items=[heading('Goleadores','Los máximos anotadores de la temporada')]
        for t in data('goleadores'):
            if int(t['goles'])<=0:continue
            items.append(panel(row(txt(t['posicion'],12,MUTED),badge(t['id_equipo'],38),col(txt(t['nombre'],14,INK,True),txt(team(t['id_equipo'])['nombre'],11,MUTED),expand=True,spacing=3),col(txt(t['goles'],24,GREEN,True),txt('GOLES',9,MUTED),horizontal_alignment=ft.CrossAxisAlignment.CENTER),spacing=8),12))
        return items if len(items)>1 else items+[panel(txt('Sin goles registrados.',13,MUTED))]
    def sanctions():
        items=[heading('Disciplina','5 amarillas = 1 partido de suspensión')]; bans=data('sanciones');players={p['id_jugador']:p for p in data('jugadores')};pending=[s for s in bans if s['estado']=='PENDIENTE'];items.append(panel(col(txt('SUSPENSIONES VIGENTES',11,MUTED,True),txt(len(pending),30,RED if pending else GREEN,True))))
        for s in pending:
            p=players.get(s['id_jugador'],{});items.append(panel(row(badge(s['id_equipo'],36),col(txt(p.get('nombre',s['id_jugador']),14,INK,True),txt(f"{s['motivo']} · Partido {s['partido_suspension']}",11,RED),txt(team(s['id_equipo'])['nombre'],11,MUTED),expand=True,spacing=3))))
        items.append(txt('Tarjetas acumuladas',19,INK,True))
        for t in sorted(data('goleadores'),key=lambda x:(-int(x['amarillas_ciclo']),-int(x['amarillas_total']),x['nombre'])):
            if not (int(t['amarillas_total']) or int(t['rojas_total'])):continue
            bars=row(*[ft.Container(width=10,height=15,border_radius=2,bgcolor=YELLOW if k<int(t['amarillas_ciclo']) else LINE) for k in range(5)],spacing=4)
            items.append(panel(row(badge(t['id_equipo'],34),col(txt(t['nombre'],13,INK,True),txt(team(t['id_equipo'])['nombre'],11,MUTED),bars,expand=True,spacing=4),col(txt(f"{t['amarillas_total']} TA",12,YELLOW,True),txt(f"{t['rojas_total']} TR",11,RED),spacing=4)),12))
        if any(s['estado']!='PENDIENTE' for s in bans):
            items.append(txt('Historial de suspensiones',18,INK,True))
            for s in bans:
                if s['estado']=='PENDIENTE':continue
                items.append(panel(col(txt(players.get(s['id_jugador'],{}).get('nombre',s['id_jugador']),13,INK,True),txt(f"{s['motivo']} · {s['estado']} · {s['partido_suspension'] or 'Sin próximo partido'}",11,MUTED)),12))
        return items
    body=ft.Column(expand=True,scroll=ft.ScrollMode.AUTO,spacing=12)
    status=ft.Text('',size=11,color=MUTED)
    async def refresh(e=None):
        if state['loading']:return
        state.update(loading=True,error='');render()
        try:
            d=await asyncio.to_thread(get)
            for k in ['equipos','jugadores','partidos','jornadas','posiciones','goleadores','sanciones']:
                if not isinstance(d.get(k),list):raise ValueError('Respuesta de la liga incompleta.')
            state.update(data=d,stale=False)
            try:
                cache.parent.mkdir(parents=True,exist_ok=True);tmp=cache.with_suffix('.tmp');tmp.write_text(json.dumps(d,ensure_ascii=False),encoding='utf8');tmp.replace(cache)
            except OSError:pass
        except Exception as ex:state.update(error=str(ex),stale=bool(state['data']))
        finally:state['loading']=False;render()
    def navigate(e):state['tab']=e.control.selected_index;render()
    nav=ft.NavigationBar(bgcolor=PANEL,indicator_color='#3B5230',selected_index=0,on_change=navigate,destinations=[ft.NavigationBarDestination(icon=i,label=l) for i,l in [(ft.Icons.HOME,'Inicio'),(ft.Icons.SPORTS_SOCCER,'Partidos'),(ft.Icons.LEADERBOARD,'Tabla'),(ft.Icons.EMOJI_EVENTS,'Goleo'),(ft.Icons.STYLE,'Sanciones')]])
    def render():
        nav.selected_index=state['tab']; controls=[]
        if state['loading']:controls.append(ft.ProgressBar(color=GREEN,bgcolor=LINE))
        if state['error']:controls.append(panel(col(txt('No se pudo conectar o actualizar',15,YELLOW,True),txt(state['error'],12,MUTED),ft.TextButton('Reintentar',on_click=refresh)),12))
        if state['stale']:controls.append(panel(txt('Datos guardados · Pueden estar desactualizados',12,YELLOW),10))
        if state['data']:controls.extend([home,fixtures,standings,scorers,sanctions][state['tab']]())
        elif not state['loading']:controls.append(panel(col(txt('Sin información disponible',18,INK,True),txt('Conéctate a internet para consultar la liga por primera vez.',13,MUTED),ft.TextButton('Actualizar',on_click=refresh))))
        body.controls=controls; status.value=('Actualizando…' if state['loading'] else 'Copia local' if state['stale'] else 'Sin conexión con la liga' if state['error'] else 'Datos de la liga')+(' · '+str(state['data'].get('actualizado_en',''))[:16].replace('T',' ')+' UTC' if state['data'] else '');page.update()
    header=ft.Container(padding=ft.Padding(0,12,0,6),content=row(ft.Container(bgcolor=GREEN,width=42,height=42,border_radius=12,alignment=ft.Alignment(0,0),content=ft.Icon(ft.Icons.SPORTS_SOCCER,color=BG,size=25)),col(txt('LIGA 360',23,INK,True),txt('TU LIGA, EN UN SOLO LUGAR',10,MUTED),spacing=1,expand=True),ft.IconButton(icon=ft.Icons.REFRESH,icon_color=GREEN,on_click=refresh)))
    page.navigation_bar=nav;page.add(ft.SafeArea(expand=True,content=ft.Container(padding=ft.Padding(14,0,14,8),content=col(header,body,status,expand=True,spacing=8))));render();page.run_task(refresh)
if __name__=='__main__':ft.run(main)
