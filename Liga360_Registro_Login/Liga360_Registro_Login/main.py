"""Liga 360 Registro: cliente de escritorio con acceso administrativo."""
import os, json, queue, threading
from pathlib import Path
from datetime import datetime
import tkinter as tk
import customtkinter as ctk
from api import get, admin

BG='#F3F6F5'; PAPER='#FFFFFF'; INK='#142B28'; MUTED='#61736F'; GREEN='#087F68'; DEEP='#113C36'; LIME='#D8F99A'; LINE='#DCE6E3'; SOFT='#E4F4EE'; RED='#B42338'; AMBER='#916000'
YELLOW_BG='#FFF4CD'; YELLOW_ACTIVE='#F5C842'; YELLOW_INK='#654600'; RED_BG='#FDE8EB'; RED_ACTIVE='#D84054'

def card_next(values,k,number=0):
    g,y,r=values
    if k==1:
        if number==1: y=0 if y==1 else 1
        else:
            if r: return values[:]
            y=1 if y==2 else 2
    elif k==2:
        if y==2: return values[:]
        r=1-r
    return [g,y,r]
STORE=Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'Liga360RegistroStudio'
ctk.set_appearance_mode('light')

def font(size=14,bold=False): return ctk.CTkFont(family='Segoe UI',size=size,weight='bold' if bold else 'normal')
def label(parent,text='',size=14,color=INK,bold=False,**kw): return ctk.CTkLabel(parent,text=str(text),font=font(size,bold),text_color=color,**kw)
def frame(parent,color=PAPER,radius=16,**kw): return ctk.CTkFrame(parent,fg_color=color,corner_radius=radius,**kw)
def button(parent,text,command,kind='primary',**kw):
    colors={'primary':(GREEN,'#056653',PAPER,0),'secondary':(PAPER,SOFT,INK,1),'lime':(LIME,'#C7EE82',DEEP,0),'ghost':(BG,SOFT,INK,0)}
    bg,hover,fg,border=colors[kind]; opts=dict(fg_color=bg,hover_color=hover,text_color=fg,border_width=border,border_color=LINE,corner_radius=9,height=40,font=font(13,True));opts.update(kw)
    return ctk.CTkButton(parent,text=text,command=command,**opts)
def txt(v): return str(v or '')
def integer(v):
    try:return int(v)
    except (ValueError,TypeError):return 0

class App(ctk.CTk):
    def __init__(self):
        super().__init__(); self.title('LIGA 360 | Registro de partidos'); self.geometry('1220x820'); self.minsize(1040,680); self.configure(fg_color=BG)
        self.data={}; self.match=None; self.players=[]; self.values={}; self.side=''; self.busy=False; self.events=queue.Queue();self.last_sync='';self.connected=False;self.page='home';self.history=False;self.search='';self.controls=[];self.credential=''
        try:self.iconbitmap(str(Path(__file__).with_name('icon.ico')))
        except (tk.TclError,OSError):pass
        self.protocol('WM_DELETE_WINDOW',self.close);self.after(70,self.poll);self.login()
    def login(self, notice=''):
        self.page='login';self.credential=''
        for w in self.winfo_children():w.destroy()
        outer=frame(self,BG,0);outer.pack(fill='both',expand=True,padx=36,pady=32)
        card=frame(outer,PAPER,24,border_width=1,border_color=LINE,width=780,height=490)
        card.place(relx=.5,rely=.5,anchor='center');card.pack_propagate(False)
        left=frame(card,DEEP,20,width=300);left.pack(side='left',fill='y',padx=7,pady=7);left.pack_propagate(False)
        brand=frame(left,DEEP,0);brand.pack(anchor='w',padx=26,pady=(36,16))
        label(brand,'LIGA 360',31,LIME,True).pack(anchor='w')
        label(brand,'CENTRO DE REGISTRO',11,'#B7DAD0',True).pack(anchor='w')
        label(left,'Cada partido\ncuenta.',32,PAPER,True,justify='left').pack(anchor='w',padx=26,pady=(50,12))
        label(left,'Resultados, goles y disciplina\nen un solo lugar.',14,'#CEE8DF',justify='left').pack(anchor='w',padx=26)
        right=frame(card,PAPER,0);right.pack(side='left',fill='both',expand=True,padx=32,pady=46)
        label(right,'Bienvenido',29,INK,True).pack(anchor='w')
        label(right,'Acceso del encargado de la liga.',14,MUTED).pack(anchor='w',pady=(3,30))
        label(right,'Clave de acceso',13,INK,True).pack(anchor='w',pady=(0,6))
        self.key_entry=ctk.CTkEntry(right,show='●',height=46,fg_color=BG,border_color=LINE,font=font(15));self.key_entry.pack(fill='x')
        self.show_key=tk.BooleanVar(value=False)
        ctk.CTkCheckBox(right,text='Mostrar clave',variable=self.show_key,command=lambda:self.key_entry.configure(show='' if self.show_key.get() else '●'),fg_color=GREEN,hover_color='#056653',text_color=MUTED,font=font(12)).pack(anchor='w',pady=12)
        self.login_button=button(right,'Entrar',self.authenticate,height=46);self.login_button.pack(fill='x',pady=(8,0))
        self.login_status=label(right,notice,12,RED,wraplength=340,justify='left');self.login_status.pack(anchor='w',pady=12)
        self.key_entry.bind('<Return>',lambda _:self.authenticate());self.after(100,lambda:self.key_entry.focus_set() if self.page=='login' else None)
    def authenticate(self):
        if self.busy:return
        key=self.key_entry.get().strip()
        if not key:self.login_status.configure(text='Introduce tu clave de acceso.');return
        self.login_button.configure(state='disabled');self.key_entry.configure(state='disabled');self.login_status.configure(text='Verificando acceso…',text_color=MUTED)
        def success(_):
            self.credential=key;self.home();self.refresh()
        def failure(msg):
            self.key_entry.configure(state='normal');self.login_button.configure(state='normal');self.login_status.configure(text=msg,text_color=RED)
        self.task(lambda:admin('validar_acceso',credential=key),success,failure)
    def logout(self):
        if self.busy:return
        self.save_draft();self.match=None;self.data={};self.players=[];self.values={};self.connected=False;self.history=False;self.login()
    def poll(self):
        try:
            while True:
                ok,cb,err,result=self.events.get_nowait();self.busy=False
                try:(cb if ok else err)(result)
                except Exception as e:self.error(str(e))
        except queue.Empty:pass
        self.after(70,self.poll)
    def task(self,fn,cb,err=None):
        if self.busy:return
        self.busy=True
        def work():
            try:self.events.put((True,cb,err or self.error,fn()))
            except Exception as e:self.events.put((False,cb,err or self.error,str(e)))
        threading.Thread(target=work,daemon=True).start()
    def set_status(self,msg,color=MUTED):
        if hasattr(self,'status') and self.status.winfo_exists():self.status.configure(text=msg,text_color=color)
    def error(self,msg):
        self.connected=False;self.set_status(msg,RED)
    def team(self,tid):return next((t for t in self.data.get('equipos',[]) if t['id_equipo']==tid),{'nombre':tid,'abreviatura':tid,'color':GREEN})
    def badge(self,p,tid,size=44):
        t=self.team(tid); b=frame(p,t.get('color') or GREEN,12,width=size,height=size);b.pack_propagate(False);label(b,t.get('abreviatura',tid),12,PAPER,True).pack(expand=True);return b
    def shell(self,title,subtitle):
        for w in self.winfo_children():
            w.destroy()
        h=frame(self,DEEP,0);h.pack(fill='x'); brand=frame(h,DEEP,0);brand.pack(side='left',padx=28,pady=14)
        row=frame(brand,DEEP,0);row.pack(anchor='w');label(row,'LIGA',25,PAPER,True).pack(side='left');label(row,'360',25,LIME,True).pack(side='left',padx=(4,0));label(brand,'CENTRO DE REGISTRO',10,'#B7DAD0',True).pack(anchor='w')
        right=frame(h,DEEP,0);right.pack(side='right',padx=28);label(right,'TORNEO AMATEUR  /  CAPTURA',11,'#B7DAD0',True).pack(anchor='e');button(right,'Cerrar sesión',self.logout,'lime',width=112,height=30).pack(anchor='e',pady=(5,0))
        foot=frame(self,PAPER,0);foot.pack(side='bottom',fill='x');self.status=label(foot,'',12,MUTED,anchor='w',wraplength=870,justify='left');self.status.pack(side='left',padx=24,pady=7);label(foot,'LIGA 360',11,MUTED,True).pack(side='right',padx=24)
        top=frame(self,BG,0);top.pack(fill='x',padx=30,pady=(18,10));label(top,title,29,INK,True).pack(anchor='w');label(top,subtitle,14,MUTED).pack(anchor='w')
        self.body=frame(self,BG,0);self.body.pack(fill='both',expand=True,padx=30,pady=(0,12))
    def home(self):
        self.page='home';self.match=None;self.shell('Registro de partidos','Selecciona un encuentro, captura sus incidencias y guarda el resultado.')
        j=self.data.get('jornada_actual');matches=self.data.get('partidos',[]);current=[m for m in matches if str(m.get('numero'))==str(j)];done=sum(m.get('estado')=='FINALIZADO' for m in current)
        hero=frame(self.body,DEEP,18);hero.pack(fill='x',pady=(0,14));left=frame(hero,DEEP,0);left.pack(side='left',fill='both',expand=True,padx=24,pady=16)
        label(left,'JORNADA EN CURSO',11,LIME,True).pack(anchor='w');label(left,f'Jornada {j}' if j is not None else ('Torneo finalizado' if self.data else 'Cargando torneo'),27,PAPER,True).pack(anchor='w');label(left,f'{done} de {len(current)} partidos registrados' if current else 'Consulta los encuentros de la liga.',13,'#CEE8DF').pack(anchor='w',pady=(3,7));pb=ctk.CTkProgressBar(left,progress_color=LIME,fg_color='#35635B',height=6);pb.pack(fill='x',pady=(0,3));pb.set(done/max(1,len(current)))
        button(hero,'Actualizar datos',self.refresh,'lime',width=150).pack(side='right',padx=22)
        tabs=frame(self.body,BG,0);tabs.pack(fill='x',pady=(0,7));button(tabs,'Jornada actual',lambda:self.toggle_history(False),'primary' if not self.history else 'secondary',width=145).pack(side='left');button(tabs,'Historial',lambda:self.toggle_history(True),'primary' if self.history else 'secondary',width=105).pack(side='left',padx=7)
        label(tabs,'RESULTADOS CONFIRMADOS' if self.history else 'ENCUENTROS PROGRAMADOS',11,MUTED,True).pack(side='right')
        sc=ctk.CTkScrollableFrame(self.body,fg_color=BG,corner_radius=0);sc.pack(fill='both',expand=True);sc.grid_columnconfigure((0,1),weight=1,uniform='match')
        show=sorted([m for m in matches if m.get('estado')=='FINALIZADO'],key=lambda m:(integer(m.get('numero')),m['id_partido']),reverse=True) if self.history else current
        for i,m in enumerate(show):self.match_card(sc,m,i)
        if not show:label(sc,'No hay encuentros para mostrar.' if self.data else 'Conéctate para descargar los partidos. Pulsa Actualizar datos.',15,MUTED,wraplength=650).grid(row=0,column=0,columnspan=2,pady=35)
        self.set_status(('Datos actualizados · '+self.last_sync) if self.connected else ('Sin conexión confirmada · Pulsa Actualizar datos' if self.data else 'Consultando servidor…'),GREEN if self.connected else MUTED)
    def toggle_history(self,v):
        if not self.busy:self.history=v;self.home()
    def match_card(self,p,m,i):
        card=frame(p,PAPER,15,border_width=1,border_color=LINE);card.grid(row=i//2,column=i%2,sticky='nsew',padx=(0,7) if i%2==0 else (7,0),pady=6)
        done=m.get('estado')=='FINALIZADO';r=frame(card,PAPER,0);r.pack(fill='x',padx=16,pady=(10,3));label(r,f"J{m['numero']}  ·  {m['id_partido']}",11,MUTED,True).pack(side='left');label(r,'REGISTRADO' if done else 'PENDIENTE',11,GREEN if done else AMBER,True).pack(side='right')
        r=frame(card,PAPER,0);r.pack(fill='x',padx=16,pady=5);r.grid_columnconfigure((0,2),weight=1,uniform='team')
        for col,tid in [(0,m['local']),(2,m['visitante'])]:
            t=frame(r,PAPER,0);t.grid(row=0,column=col,sticky='ew');self.badge(t,tid,38).pack();label(t,self.team(tid)['nombre'],13,INK,True,wraplength=145).pack(pady=(4,0))
        label(r,f"{m['goles_local']} – {m['goles_visitante']}" if done else 'VS',23,INK if done else MUTED,True).grid(row=0,column=1,padx=6)
        bottom=frame(card,PAPER,0);bottom.pack(fill='x',padx=16,pady=(4,12));label(bottom,f"{m.get('fecha','')} · {m.get('hora_inicio','')}",11,MUTED).pack(side='left');button(bottom,'Finalizado' if done else 'Registrar  →',lambda:self.open_match(m),'secondary' if done else 'primary',height=35,width=122,state='disabled' if done else 'normal').pack(side='right')
    def refresh(self):
        if self.busy:return
        self.set_status('Actualizando información…');self.task(get,self.updated,self.refresh_error)
    def updated(self,d):self.data=d;self.connected=True;self.last_sync=datetime.now().strftime('%H:%M');self.home()
    def refresh_error(self,e):self.connected=False;self.home();self.set_status(e,RED)
    def open_match(self,m):
        if self.busy:return
        self.set_status('Cargando plantillas…');self.task(lambda:get('captura_partido',id_partido=m['id_partido']),self.capture,self.refresh_error)
    def capture(self,d):
        self.match=d['partido'];self.players=d['jugadores'];self.values={p['id_jugador']:[0,0,0] for p in self.players};self.side=self.match['local'];self.search='';self.connected=True
        if self.match.get('estado')=='FINALIZADO':self.refresh();return
        try:
            old=json.loads(self.draft_path().read_text(encoding='utf8'))
            for p in self.players:
                v=old.get('values',{}).get(p['id_jugador']);
                if not p['suspendido'] and isinstance(v,list) and len(v)==3 and all(type(x)==int and 0<=x<=limit for x,limit in zip(v,(99,2,1))) and not(v[1]==2 and v[2]):self.values[p['id_jugador']]=v
        except (OSError,ValueError,TypeError):pass
        self.capture_view()
    def draft_path(self):return STORE/('borrador_'+self.match['id_partido']+'.json')
    def save_draft(self):
        if not self.match:return
        try:
            STORE.mkdir(parents=True,exist_ok=True);p=self.draft_path();tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps({'values':self.values}),encoding='utf8');tmp.replace(p)
        except OSError:self.set_status('No se pudo conservar la captura.',RED)
    def totals(self):return [sum(self.values[p['id_jugador']][0] for p in self.players if p['id_equipo']==t) for t in (self.match['local'],self.match['visitante'])]
    def capture_view(self):
        self.page='capture';m=self.match;self.shell('Captura de resultado',f"Jornada {m['numero']}  /  {m['id_partido']}  ·  {m.get('fecha','')}  ·  {m.get('hora_inicio','')}")
        bar=frame(self.body,DEEP,16);bar.pack(fill='x',pady=(0,12));button(bar,'←  Volver',self.back,'lime',width=100,height=35).pack(side='left',padx=16);mid=frame(bar,DEEP,0);mid.pack(side='left',fill='both',expand=True,pady=12);mid.grid_columnconfigure((0,2),weight=1,uniform='score')
        for col,tid in [(0,m['local']),(2,m['visitante'])]:
            f=frame(mid,DEEP,0);f.grid(row=0,column=col,sticky='ew');self.badge(f,tid,38).pack();label(f,self.team(tid)['nombre'],16,PAPER,True).pack(pady=(3,0));label(f,'LOCAL' if col==0 else 'VISITANTE',10,'#B7DAD0',True).pack()
        self.score=label(mid,'0 – 0',37,LIME,True);self.score.grid(row=0,column=1,padx=14);self.save_button=button(bar,'Guardar',self.review,'lime',width=160);self.save_button.pack(side='right',padx=16)
        area=frame(self.body,BG,0);area.pack(fill='both',expand=True);area.grid_columnconfigure(0,weight=3);area.grid_columnconfigure(1,weight=1,minsize=225);area.grid_rowconfigure(0,weight=1)
        left=frame(area,PAPER,16,border_width=1,border_color=LINE);left.grid(row=0,column=0,sticky='nsew',padx=(0,12));right=frame(area,PAPER,16,border_width=1,border_color=LINE);right.grid(row=0,column=1,sticky='nsew')
        label(left,'1  /  Captura las incidencias',17,INK,True).pack(anchor='w',padx=15,pady=(12,7));tabs=frame(left,PAPER,0);tabs.pack(fill='x',padx=12)
        for tid in (m['local'],m['visitante']):button(tabs,self.team(tid)['nombre'],lambda tid=tid:self.switch(tid),'primary' if tid==self.side else 'secondary',height=35).pack(side='left',fill='x',expand=True,padx=3)
        self.search_var=tk.StringVar(value=self.search);entry=ctk.CTkEntry(left,textvariable=self.search_var,placeholder_text='Buscar jugador por nombre o dorsal',height=36,border_color=LINE,fg_color=BG,font=font(13));entry.pack(fill='x',padx=15,pady=(9,5));self.search_var.trace_add('write',self.filter_players)
        cols=frame(left,PAPER,0);cols.pack(fill='x',padx=18);label(cols,'JUGADOR',10,MUTED,True).pack(side='left');label(cols,'GOLES           TARJETAS AMARILLAS     ROJA',10,MUTED,True).pack(side='right',padx=9)
        label(left,'Pulsa una tarjeta para añadirla o retirarla. La 2ª amarilla implica expulsión.',11,MUTED,wraplength=650,justify='left').pack(anchor='w',padx=18,pady=(2,5))
        self.player_scroll=ctk.CTkScrollableFrame(left,fg_color=PAPER,corner_radius=0);self.player_scroll.pack(fill='both',expand=True,padx=8,pady=(0,8))
        label(right,'2  /  Resumen',17,INK,True).pack(anchor='w',padx=14,pady=(13,4));label(right,'Solo las incidencias capturadas',11,MUTED,wraplength=210).pack(anchor='w',padx=14);self.summary=ctk.CTkScrollableFrame(right,fg_color=PAPER,corner_radius=0);self.summary.pack(fill='both',expand=True,padx=7,pady=7);self.count=label(right,'',12,GREEN,True);self.count.pack(anchor='w',padx=15,pady=(0,8));label(right,'Marcador automático. Los suspendidos no se pueden editar. Las sanciones se calculan automáticamente.',11,MUTED,wraplength=205,justify='left').pack(anchor='w',padx=15,pady=(0,12))
        self.draw_players();self.update_summary();self.set_status('')
    def filter_players(self,*_):
        self.search=self.search_var.get();self.draw_players()
    def switch(self,tid):
        if self.busy:return
        self.side=tid;self.search='';self.capture_view()
    def draw_players(self):
        for w in self.player_scroll.winfo_children():w.destroy()
        q=self.search.strip().casefold();players=[p for p in self.players if p['id_equipo']==self.side and (not q or q in p['nombre'].casefold() or q==str(p['dorsal']))];players.sort(key=lambda p:integer(p['dorsal']))
        for p in players:
            pid=p['id_jugador'];v=self.values[pid];blocked=p['suspendido'];row=frame(self.player_scroll,BG,9);row.pack(fill='x',pady=3,padx=3);row.grid_columnconfigure(1,weight=1)
            label(row,p['dorsal'],15,GREEN,True,width=33).grid(row=0,column=0,padx=4,pady=8);info=frame(row,BG,0);info.grid(row=0,column=1,sticky='w',pady=5);label(info,p['nombre'],13,INK,True,anchor='w',wraplength=195,justify='left').pack(anchor='w');discipline=label(info,'SUSPENDIDO' if blocked else f"{p['posicion']} · {p['amarillas_ciclo']} TA acumuladas",11,RED if blocked else MUTED);discipline.pack(anchor='w');st='disabled' if blocked else 'normal'
            gl=label(row,v[0],15,INK,True,width=23);gl.grid(row=0,column=3);button(row,'−',lambda pid=pid,gl=gl:self.change(pid,0,-1,gl),'secondary',width=28,height=30,state=st).grid(row=0,column=2,padx=2);button(row,'+',lambda pid=pid,gl=gl:self.change(pid,0,1,gl),'secondary',width=28,height=30,state=st).grid(row=0,column=4,padx=2)
            cards=frame(row,BG,0);cards.grid(row=0,column=5,padx=(12,10),pady=6)
            controls=[]
            def render(pid=pid,controls=controls,blocked=blocked,p=p,discipline=discipline):
                _,y,r=self.values[pid]
                if not blocked:
                    notes=[]
                    if y==2 or r:notes.append('Expulsión')
                    if integer(p['amarillas_ciclo'])+y>=5:notes.append('5 TA · suspensión')
                    discipline.configure(text=' · '.join(notes) if notes else f"{p['posicion']} · {p['amarillas_ciclo']} TA acumuladas",text_color=RED if notes else MUTED)
                for i,w in enumerate(controls):
                    active=y>=i+1 if i<2 else bool(r)
                    color=(YELLOW_ACTIVE if active else YELLOW_BG) if i<2 else (RED_ACTIVE if active else RED_BG)
                    ink=YELLOW_INK if i<2 else (PAPER if active else RED)
                    unavailable=blocked or (i==1 and bool(r)) or (i==2 and y==2)
                    w.configure(text=(('1ª','2ª','TR')[i]+(' ✓' if active else '')),fg_color=color,text_color=ink,border_color=('#D6A51F' if i<2 else '#ECA2AD') if active else LINE,border_width=2 if active else 1,state='disabled' if unavailable else 'normal',text_color_disabled=MUTED)
            def click(k,n=0,pid=pid,render=render):
                if self.busy:return
                self.values[pid]=card_next(self.values[pid],k,n)
                render();self.changed()
            for i,caption in enumerate(('1ª','2ª','TR')):
                w=ctk.CTkButton(cards,text=caption,width=46 if i<2 else 49,height=36,corner_radius=7,font=font(12,True),fg_color=YELLOW_BG if i<2 else RED_BG,hover_color='#F6DA75' if i<2 else '#F5BAC2',text_color=YELLOW_INK if i<2 else RED,command=(lambda click=click,i=i:click(1,i+1)) if i<2 else (lambda click=click:click(2)))
                w.pack(side='left',padx=(2,2) if i<2 else (8,2));controls.append(w)
            render()
        if not players:label(self.player_scroll,'No se encontraron jugadores.',13,MUTED).pack(pady=20)
    def change(self,pid,k,delta,widget):
        if self.busy:return
        self.values[pid][k]=max(0,min(99,self.values[pid][k]+delta));widget.configure(text=str(self.values[pid][k]));self.changed()
    def changed(self):self.save_draft();self.update_summary()
    def update_summary(self):
        a,b=self.totals();self.score.configure(text=f'{a} – {b}');
        for w in self.summary.winfo_children():w.destroy()
        count=0
        for tid in (self.match['local'],self.match['visitante']):
            label(self.summary,self.team(tid)['nombre'],12,GREEN,True).pack(anchor='w',padx=3,pady=(6,4));ps=[p for p in self.players if p['id_equipo']==tid and any(self.values[p['id_jugador']])]
            if not ps:label(self.summary,'Sin incidencias',11,MUTED).pack(anchor='w',padx=3)
            for p in ps:
                count+=1;g,y,r=self.values[p['id_jugador']];card=frame(self.summary,BG,8);card.pack(fill='x',pady=3);label(card,f"#{p['dorsal']} {p['nombre']}",11,INK,True,wraplength=170,justify='left').pack(anchor='w',padx=7,pady=(5,0));label(card,f'{g} G  ·  {y} TA  ·  {r} TR',11,MUTED).pack(anchor='w',padx=7,pady=(0,5))
        self.count.configure(text=f'{count} jugadores con incidencias')
    def review(self):
        if self.busy:return
        a,b=self.totals()
        if max(a,b)>99:
            self.set_status('Máximo 99 goles por equipo.',RED);return
        inc=[dict(id_jugador=p,goles=v[0],amarillas=v[1],roja_directa=v[2]) for p,v in self.values.items() if any(v)]
        self.submit(a,b,inc)
    def submit(self,a,b,inc):
        if self.busy:return
        self.save_draft();mid=self.match['id_partido'];self.set_status('',GREEN)
        self.save_button.configure(state='disabled',text='Guardar')
        def ok(r):
            try:self.draft_path().unlink(missing_ok=True)
            except OSError:pass
            for m in self.data.get('partidos',[]):
                if m['id_partido']==mid:m.update(estado='FINALIZADO',goles_local=a,goles_visitante=b)
            self.match=None;self.home();self.set_status('Resultado guardado · '+mid,GREEN)
            def fresh(d):
                self.updated(d);self.set_status('Resultado guardado · '+mid,GREEN)
            self.task(get,fresh,lambda e:self.set_status('Resultado guardado. No se pudo actualizar la lista: '+e,AMBER))
        def fail(e):
            self.save_button.configure(state='normal',text='Guardar')
            self.set_status('No se pudo guardar: '+e,RED)
        self.task(lambda:admin('registrar_partido',credential=self.credential,id_partido=mid,goles_local=a,goles_visitante=b,incidencias=inc),ok,fail)
    def back(self):
        if not self.busy:self.save_draft();self.home()
    def close(self):
        if self.busy:
            self.set_status('Guardado en curso.',AMBER);return
        self.save_draft();self.credential='';self.destroy()

if __name__=='__main__':
    App().mainloop()
