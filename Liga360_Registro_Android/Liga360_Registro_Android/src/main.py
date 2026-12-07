import asyncio, json, os, re
from pathlib import Path
import flet as ft
from api import get, admin, AuthError
from model import change, valid, payload

BG='#F1F5F3'; WHITE='#FFFFFF'; DEEP='#103B35'; INK='#142D28'; MUTED='#60756F'; GREEN='#087F68'; LIME='#D8F99A'; LINE='#DCE7E2'; SOFT='#E4F4EE'; RED='#B42338'; YELLOW='#F5C842'; AMBER='#825800'

def main(page:ft.Page):
    page.title='LIGA 360 Registro'; page.theme_mode=ft.ThemeMode.LIGHT; page.bgcolor=BG; page.padding=0
    store=Path(os.environ.get('FLET_APP_STORAGE_DATA') or Path.home()/'.liga360_registro')/'drafts'
    s=dict(key='',data={},match=None,players=[],values={},side='',filter='',history=False,only=False,busy=False,screen='login')
    def text(v,size=14,color=INK,bold=False,**kw):return ft.Text(str(v),size=size,color=color,weight=ft.FontWeight.BOLD if bold else ft.FontWeight.NORMAL,**kw)
    def row(*a,**kw):return ft.Row(controls=list(a),**kw)
    def col(*a,**kw):return ft.Column(controls=list(a),**kw)
    def panel(c,bg=WHITE,p=14):return ft.Container(content=c,bgcolor=bg,border_radius=18,padding=p)
    def center(c):return ft.Container(content=c,alignment=ft.Alignment(0,0))
    def btn(label,fn,bg=GREEN,fg=WHITE,expand=False):return ft.Container(expand=expand,height=48,bgcolor=bg,border_radius=12,alignment=ft.Alignment(0,0),content=text(label,14,fg,True),on_click=fn)
    def action(label,fn,bg=SOFT,fg=GREEN,w=48):return ft.Container(width=w,height=46,bgcolor=bg,border_radius=10,alignment=ft.Alignment(0,0),content=text(label,15,fg,True),on_click=fn)
    def team(t):return next((x for x in s['data'].get('equipos',[]) if x['id_equipo']==t),dict(nombre=t,abreviatura=t,color=GREEN))
    def badge(t):
        x=team(t);return ft.Container(width=40,height=40,bgcolor=x['color'],border_radius=12,alignment=ft.Alignment(0,0),content=text(x['abreviatura'],12,WHITE,True))
    def club(t,dark=False):return col(badge(t),text(team(t)['nombre'],12,WHITE if dark else INK,True,text_align=ft.TextAlign.CENTER),expand=True,horizontal_alignment=ft.CrossAxisAlignment.CENTER,spacing=4)
    status=text('',12,MUTED); progress=ft.ProgressBar(color=GREEN,visible=False); header=ft.Container(); body=ft.Column(expand=True,scroll=ft.ScrollMode.AUTO,spacing=10); footer=ft.Container(); root=col(header,progress,body,status,footer,expand=True,spacing=8)
    page.add(ft.SafeArea(expand=True,content=ft.Container(expand=True,padding=12,content=root)))
    def message(v='',error=False):status.value=v;status.color=RED if error else GREEN;page.update()
    def lock(v):s['busy']=v;progress.visible=v;page.update()
    def shell(title,sub=''):
        header.content=panel(row(col(text('LIGA 360',22,WHITE,True),text(title,12,LIME,True),spacing=2,expand=True),text(sub,11,'#C5E1D8')),DEEP,12)
        body.controls=[];footer.content=None;status.value='';page.update()
    async def login(e=None):
        if s['busy']:return
        key=(password.value or '').strip()
        if not key:message('Introduce la clave de acceso.',True);return
        lock(True)
        try:
            await asyncio.to_thread(admin,'validar_acceso',credential=key)
            s['key']=key;password.value='';s['screen']='home';home();await load_locked()
        except Exception as ex:message(str(ex),True)
        finally:lock(False)
    def show_key(e):password.password=not password.password;page.update()
    password=ft.TextField(label='Clave de acceso',password=True,on_submit=login,border_radius=12)
    def login_view():
        s['screen']='login';shell('REGISTRO DE PARTIDOS');body.controls=[panel(col(text('Cada partido cuenta.',32,WHITE,True),text('Resultados y disciplina en un solo lugar.',15,'#C5E1D8'),spacing=12),DEEP,22),panel(col(text('Bienvenido',25,INK,True),text('Acceso del encargado de la liga.',14,MUTED),password,ft.TextButton('Mostrar / ocultar clave',on_click=show_key),btn('Entrar',login),spacing=12),WHITE,18)];page.update()
    def logout(e):
        if s['busy']:return
        save_draft();s.update(key='',data={},match=None,players=[],values={},history=False);password.value='';login_view()
    async def load_locked():
        try:
            d=await asyncio.to_thread(get,'resumen')
            if not all(isinstance(d.get(k),list) for k in ('partidos','equipos','jornadas')):raise ValueError('Respuesta incompleta de la liga.')
            s['data']=d;home()
        except Exception as ex:message(str(ex),True)
    async def refresh(e=None):
        if s['busy']:return
        lock(True)
        try:await load_locked()
        finally:lock(False)
    def history(e):
        if s['busy']:return
        s['history']=not s['history'];home()
    def home():
        s['screen']='home';s['match']=None;shell('REGISTRO DE PARTIDOS');j=s['data'].get('jornada_actual');ms=s['data'].get('partidos',[]);current=[m for m in ms if str(m['numero'])==str(j)];n=sum(m['estado']=='FINALIZADO' for m in current)
        body.controls=[row(text('Partidos',27,INK,True,expand=True),ft.TextButton('Salir',on_click=logout)),panel(col(text('JORNADA ACTUAL',11,LIME,True),text(f'Jornada {j}' if j is not None else ('Torneo finalizado' if s['data'] else 'Liga 360'),28,WHITE,True),text(f'{n} de {len(current)} registrados',13,'#C5E1D8'),ft.ProgressBar(value=n/max(1,len(current)),color=LIME,bgcolor='#42645C')),DEEP),row(btn('Historial' if not s['history'] else 'Jornada actual',history,SOFT,GREEN,True),btn('Actualizar',refresh,GREEN,WHITE,True))]
        matches=[m for m in ms if m['estado']=='FINALIZADO'][::-1] if s['history'] else current
        for m in matches:
            done=m['estado']=='FINALIZADO'
            async def open_this(e,m=m):await open_match(m)
            score=f"{m['goles_local']} – {m['goles_visitante']}" if done else 'VS'
            body.controls.append(panel(col(row(text(f"J{m['numero']} · {m['id_partido']}",11,MUTED,True,expand=True),text('REGISTRADO' if done else 'PENDIENTE',10,GREEN if done else AMBER,True)),row(club(m['local']),text(score,25,INK,True),club(m['visitante'])),text(f"{m['fecha']} · {m['hora_inicio']}",12,MUTED),*([] if done else [btn('Registrar partido',open_this)]),spacing=10)))
        if not matches:body.controls.append(panel(text('No hay encuentros en esta sección.',14,MUTED)))
        page.update()
    def draft_path():return store/(re.sub(r'[^A-Za-z0-9_-]','_',s['match']['id_partido'])+'.json')
    def save_draft():
        if not s['match']:return
        try:
            store.mkdir(parents=True,exist_ok=True);p=draft_path();tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(s['values']),encoding='utf8');tmp.replace(p)
        except OSError:pass
    async def open_match(m):
        if s['busy']:return
        lock(True)
        try:
            d=await asyncio.to_thread(get,'captura_partido',id_partido=m['id_partido'])
            if d['partido']['estado']=='FINALIZADO':await load_locked();message('El partido ya está registrado.');return
            s.update(match=d['partido'],players=d['jugadores'],values={p['id_jugador']:[0,0,0] for p in d['jugadores']},side=d['partido']['local'],filter='',only=False,screen='capture')
            try:
                old=json.loads(draft_path().read_text(encoding='utf8'))
                for p in s['players']:
                    v=old.get(p['id_jugador']);
                    if not p['suspendido'] and valid(v):s['values'][p['id_jugador']]=v
            except (OSError,ValueError,TypeError,AttributeError):pass
            capture()
        except Exception as ex:message(str(ex),True)
        finally:lock(False)
    def back(e):
        if s['busy']:return
        save_draft();home()
    score=text('0 – 0',32,LIME,True); summary=text('',12,MUTED); player_list=ft.Column(spacing=8); tabs=ft.Row(); search=ft.TextField(hint_text='Buscar nombre o dorsal',border_radius=12)
    def tally():
        m=s['match'];a,b=[sum(s['values'][p['id_jugador']][0] for p in s['players'] if p['id_equipo']==t) for t in (m['local'],m['visitante'])];score.value=f'{a} – {b}';summary.value=f"{sum(any(v) for v in s['values'].values())} jugadores con incidencias";page.update()
    def switch(t):
        if s['busy']:return
        s.update(side=t,filter='');search.value='';draw_tabs();draw_players()
    def draw_tabs():
        m=s['match'];tabs.controls=[btn(team(t)['nombre'],lambda e,t=t:switch(t),GREEN if s['side']==t else SOFT,WHITE if s['side']==t else GREEN,True) for t in (m['local'],m['visitante'])]
    def search_change(e):s['filter']=e.control.value or '';draw_players()
    search.on_change=search_change
    def toggle_only(e):
        if s['busy']:return
        s['only']=not s['only'];draw_players()
    def draw_players():
        player_list.controls=[];q=s['filter'].casefold().strip()
        for p in s['players']:
            pid=p['id_jugador'];v=s['values'][pid]
            if p['id_equipo']!=s['side'] or (q and q not in p['nombre'].casefold() and q!=str(p['dorsal'])) or (s['only'] and not any(v)):continue
            blocked=p['suspendido'];g=text(v[0],19,INK,True);note=text('',11,MUTED);controls={}
            def paint(pid=pid,p=p,g=g,note=note,controls=controls):
                a,y,r=s['values'][pid];g.value=str(a);notes=[]
                if p['suspendido']:notes.append('SUSPENDIDO')
                if y==2 or r:notes.append('Expulsión')
                if int(p['amarillas_ciclo'])+y>=5:notes.append('5 amarillas · suspensión')
                note.value=' · '.join(notes) if notes else f"{p['posicion']} · {p['amarillas_ciclo']} TA acumuladas";note.color=RED if notes else MUTED
                for k,active in [('yellow1',y>=1),('yellow2',y>=2),('red',bool(r))]:
                    c=controls[k];c.bgcolor=('#D84054' if active else '#FDE8EB') if k=='red' else (YELLOW if active else '#FFF4CD');c.content.value=({'yellow1':'1ª','yellow2':'2ª','red':'TR'}[k])+(' ✓' if active else '');c.content.color=(WHITE if active else RED) if k=='red' else AMBER
            def tap(k,pid=pid,p=p,paint=paint):
                if s['busy'] or p['suspendido']:return
                s['values'][pid]=change(s['values'][pid],k);save_draft();paint();tally()
                if s['only'] and not any(s['values'][pid]):draw_players()
            for k,lab in [('yellow1','1ª'),('yellow2','2ª'),('red','TR')]:controls[k]=action(lab,lambda e,k=k,tap=tap:tap(k),w=46)
            paint(); player_list.controls.append(panel(col(row(ft.Container(width=34,height=34,bgcolor=SOFT,border_radius=9,alignment=ft.Alignment(0,0),content=text(p['dorsal'],14,GREEN,True)),col(text(p['nombre'],14,INK,True),note,spacing=3,expand=True)),*([] if blocked else [row(col(text('GOLES',10,MUTED,True),row(action('−',lambda e,tap=tap:tap('minus'),w=40),g,action('+',lambda e,tap=tap:tap('plus'),w=40),spacing=4),spacing=3),col(text('TARJETAS',10,MUTED,True),row(*controls.values(),spacing=3),spacing=3),alignment=ft.MainAxisAlignment.SPACE_BETWEEN,spacing=4)]),spacing=8),WHITE,10))
        if not player_list.controls:player_list.controls.append(panel(text('No hay jugadores que coincidan.',13,MUTED)))
        page.update()
    def review(e):
        if s['busy']:return
        m=s['match'];shell('RESUMEN DEL PARTIDO');body.controls=[row(ft.TextButton('← Volver',on_click=lambda e:None if s['busy'] else capture()),text('Incidencias',24,INK,True))]
        for t in (m['local'],m['visitante']):
            body.controls.append(text(team(t)['nombre'],18,GREEN,True));rows=[]
            for p in s['players']:
                v=s['values'][p['id_jugador']]
                if p['id_equipo']==t and any(v):rows.append(row(text(f"#{p['dorsal']} {p['nombre']}",13,INK,True,expand=True),text(f'{v[0]} G · {v[1]} TA · {v[2]} TR',12,MUTED)))
            body.controls.append(panel(col(*(rows or [text('Sin incidencias',13,MUTED)]))))
        footer.content=btn('Guardar',submit);page.update()
    def capture():
        if not s['match']:return
        s['screen']='capture';m=s['match'];shell('CAPTURA DE RESULTADO',f"J{m['numero']}");draw_tabs();search.value=s['filter'];body.controls=[row(ft.TextButton('← Partidos',on_click=back),text(m['id_partido'],12,MUTED)),tabs,search,ft.TextButton('Todas / solo incidencias',on_click=toggle_only),player_list];footer.content=panel(col(row(club(m['local'],True),score,club(m['visitante'],True)),center(summary),row(btn('Resumen',review,'#315D51',WHITE,True),btn('Guardar',submit,LIME,DEEP,True)),spacing=8),DEEP,10);summary.color='#C5E1D8';draw_players();tally()
    async def submit(e):
        if s['busy'] or not s['match']:return
        try:data=payload(s['match'],s['players'],s['values'])
        except ValueError as ex:message(str(ex),True);return
        save_draft();lock(True)
        try:
            await asyncio.to_thread(admin,'registrar_partido',credential=s['key'],**data)
            try:draft_path().unlink(missing_ok=True)
            except OSError:pass
            for m in s['data'].get('partidos',[]):
                if m['id_partido']==data['id_partido']:m.update(estado='FINALIZADO',goles_local=data['goles_local'],goles_visitante=data['goles_visitante'])
            home();await load_locked();message('Resultado guardado.')
        except AuthError as ex:message(str(ex)+' Vuelve a iniciar sesión.',True)
        except Exception as ex:message(str(ex)+' Comprueba el estado del partido antes de reintentar.',True)
        finally:lock(False)
    login_view()

if __name__=='__main__':ft.run(main)
