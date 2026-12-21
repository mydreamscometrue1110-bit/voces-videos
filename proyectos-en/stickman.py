# Short vertical en estilo stickman, dibujado 100 % con código (personajes consistentes, colores planos).
# Uso: python3 stickman.py <proyecto>      (necesita guion.json con "escena" por línea y la voz toma-es.mp3)
# Escenas de este motor: juicio, pregunta, tumba, trono, diacono, culpable, rio, multitud, carcel, final.
import json,sys,os,re,math,unicodedata,difflib,subprocess
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from multiprocessing import Pool

P=sys.argv[1].rstrip('/'); RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTE=f'{RAIZ}/fuentes/Anton-Regular.ttf'; SFX=f'{RAIZ}/sfx/biblioteca'
W,H,FPS,SS=1080,1920,30,2                     # SS: dibujo a 2x y reduzco (bordes suaves)
g=json.load(open(f'{P}/guion.json')); L=g['lineas']; IDI=g.get('idioma','es'); VOZ=f'{P}/toma-{IDI}.mp3'
TX={'meses':'9 MESES','culpable':'¡CULPABLE!','rio':'RÍO TÍBER','final':['SÍNODO','DEL CADÁVER'],'tumba':'FORMOSO'}; TX.update(g.get('textos_pantalla',{}))
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',VOZ],capture_output=True,text=True).stdout)
NF=int(dur*FPS)+FPS//2
NEGRO=(20,20,24); BLANCO=(255,255,255); AMARILLO=(255,214,0); ROJO=(230,40,40)

# ---------------- tiempos por palabra (Whisper + texto del guion) ----------------
norm=lambda s:re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',s.lower()).encode('ascii','ignore').decode()).replace('v','b')
cache=f'{P}/palabras-montaje.json'
if os.path.exists(cache) and os.path.getmtime(cache)>os.path.getmtime(VOZ): pal=json.load(open(cache))
else:
    from faster_whisper import WhisperModel
    a16=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',VOZ,'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True).stdout,np.int16).astype(np.float32)/32768
    seg,_=WhisperModel('small',compute_type='int8').transcribe(a16,language=IDI,word_timestamps=True)
    oidas=[(w.word.strip(),w.start,w.end) for s in seg for w in s.words]
    guion=[(i,t) for i,l in enumerate(L) for t in l['texto'].replace('…',' … ').split() if norm(t)]
    a=[norm(x[1]) for x in guion]; b=[norm(x[0]) for x in oidas]; tt=[None]*len(guion)
    for blk in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks():
        for k in range(blk.size): tt[blk.a+k]=oidas[blk.b+k][1:]
    idx=[k for k,t in enumerate(tt) if t]
    for k in range(len(tt)):
        if tt[k] is None:
            p_=max([j for j in idx if j<k],default=None); n_=min([j for j in idx if j>k],default=None)
            t0=tt[p_][1] if p_ is not None else 0.0; t1=tt[n_][0] if n_ is not None else dur
            a0=p_ if p_ is not None else -1; a1=n_ if n_ is not None else len(tt)
            tt[k]=(t0+(t1-t0)*(k-a0)/(a1-a0),t0+(t1-t0)*(k-a0+1)/(a1-a0))
    pal=[{'linea':i,'texto':t,'ini':round(tt[k][0],3),'fin':round(tt[k][1],3)} for k,(i,t) in enumerate(guion)]
    json.dump(pal,open(cache,'w'),ensure_ascii=False,indent=1)
INI=[min(p['ini'] for p in pal if p['linea']==i) for i in range(len(L))]; INI[0]=0.0
FIN=INI[1:]+[dur+0.5]
def linea_en(t): return max(i for i in range(len(L)) if INI[i]<=t)
def hablando(t,linea): return any(p['linea']==linea and p['ini']<=t<p['fin'] for p in pal)

# ---------------- primitivas (coordenadas en píxeles finales; se escalan por SS) ----------------
class D:
    def __init__(s,im): s.d=ImageDraw.Draw(im)
    def S(s,v): return int(round(v*SS))
    def line(s,pts,w=10,c=NEGRO): s.d.line([(s.S(x),s.S(y)) for x,y in pts],fill=c,width=s.S(w),joint='curve')
    def circ(s,x,y,r,fill=BLANCO,ol=NEGRO,w=8): s.d.ellipse([s.S(x-r),s.S(y-r),s.S(x+r),s.S(y+r)],fill=fill,outline=ol,width=s.S(w) if ol else 0)
    def ell(s,box,fill,ol=NEGRO,w=6): s.d.ellipse([s.S(v) for v in box],fill=fill,outline=ol,width=s.S(w) if ol else 0)
    def rect(s,box,fill,ol=NEGRO,w=8,r=0): s.d.rounded_rectangle([s.S(v) for v in box],radius=s.S(r),fill=fill,outline=ol,width=s.S(w) if ol else 0)
    def poly(s,pts,fill,ol=NEGRO,w=8):
        s.d.polygon([(s.S(x),s.S(y)) for x,y in pts],fill=fill)
        if ol: s.line(list(pts)+[pts[0]],w,ol)
    def arc(s,box,a0,a1,w=8,c=NEGRO): s.d.arc([s.S(v) for v in box],a0,a1,fill=c,width=s.S(w))
    def text(s,xy,txt,size,fill=BLANCO,stroke=10,anchor='mm',rot=0):
        f=ImageFont.truetype(FUENTE,s.S(size))
        s.d.text((s.S(xy[0]),s.S(xy[1])),txt,font=f,fill=fill,stroke_width=s.S(stroke),stroke_fill=NEGRO,anchor=anchor)

def stick(d,x,y,s=1.0,t=0.0,expr='normal',sombrero=None,pose='abajo',habla=False,muerto=False,cuerpo=NEGRO,cara=BLANCO,ropa=None,mira=0):
    """Personaje: cabeza redonda grande, ojos enormes, cuerpo de palo. (x,y)=pies."""
    bob=0 if muerto else math.sin(t*5+x*0.01)*4*s
    y=y+bob; hip=(x,y-150*s); cuello=(x,y-300*s); cab=(x,y-390*s); R=95*s
    w=11*s
    if ropa:                                             # túnica/casulla (trapecio de color)
        d.poly([(x-30*s,cuello[1]+5*s),(x+30*s,cuello[1]+5*s),(x+80*s,y-20*s),(x-80*s,y-20*s)],ropa,NEGRO,6*s)
    else: d.line([cuello,hip],w,cuerpo)
    # piernas
    pa=0 if muerto else math.sin(t*5)*6*s
    d.line([(x-(10*s),y-140*s if ropa else hip[1]),(x-45*s-pa,y)],w,cuerpo); d.line([(x+10*s,y-140*s if ropa else hip[1]),(x+45*s+pa,y)],w,cuerpo)
    # brazos
    hom=(x,cuello[1]+30*s); osc=math.sin(t*6)*8*s
    if pose=='señala':   A=[(hom,(x+150*s,hom[1]-40*s+osc)),(hom,(x-70*s,hom[1]+110*s))]
    elif pose=='arriba': A=[(hom,(x-110*s,hom[1]-140*s+osc)),(hom,(x+110*s,hom[1]-140*s-osc))]
    elif pose=='cava':   A=[(hom,(x+120*s,hom[1]+60*s+osc*3)),(hom,(x+90*s,hom[1]+20*s+osc*3))]
    elif pose=='antorcha':A=[(hom,(x+90*s,hom[1]-120*s+osc)),(hom,(x-80*s,hom[1]+90*s))]
    elif pose=='sentado':A=[(hom,(x-90*s,hom[1]+70*s)),(hom,(x+90*s,hom[1]+70*s))]
    elif pose=='cara':   A=[(hom,(x-60*s,cab[1]+40*s)),(hom,(x+60*s,cab[1]+40*s))]
    else:                A=[(hom,(x-75*s,hom[1]+120*s)),(hom,(x+75*s,hom[1]+120*s))]
    for a,b in A: d.line([a,b],w,cuerpo)
    # cabeza
    d.circ(cab[0],cab[1],R,cara,NEGRO,8*s)
    ex=[cab[0]-40*s,cab[0]+40*s]; ey=cab[1]-10*s; parp=(not muerto) and (t*0.7+x*0.003)%3.2<0.12
    for e in ex:
        if muerto:
            for k in (-1,1): d.line([(e-18*s,ey-18*s*k),(e+18*s,ey+18*s*k)],7*s)
        elif parp: d.line([(e-22*s,ey),(e+22*s,ey)],7*s)
        else:
            rr=36*s if expr in('sorpresa','miedo') else 31*s
            d.circ(e,ey,rr,BLANCO,NEGRO,6*s); d.circ(e+mira*9*s,ey+5*s,15*s,NEGRO,None); d.circ(e+mira*9*s-5*s,ey,5*s,BLANCO,None)
    # cejas
    if expr=='enfado':  [d.line([(e-30*s,ey-50*s+(-12*s if e<cab[0] else 14*s)),(e+30*s,ey-50*s+(14*s if e<cab[0] else -12*s))],13*s) for e in ex]
    if expr in('triste','miedo'): [d.line([(e-28*s,ey-50*s+(12*s if e<cab[0] else -12*s)),(e+28*s,ey-50*s+(-12*s if e<cab[0] else 12*s))],11*s) for e in ex]
    if expr=='sorpresa': [d.arc((e-24*s,ey-62*s,e+24*s,ey-34*s),200,340,7*s) for e in ex]
    # boca
    my=cab[1]+45*s
    if muerto: d.line([(cab[0]-25*s,my),(cab[0]+25*s,my)],7*s); d.ell((cab[0]+2*s,my,cab[0]+22*s,my+26*s),(240,110,130),NEGRO,5*s)
    elif habla:
        ab=(abs(math.sin(t*18))*0.8+0.2)*26*s; d.ell((cab[0]-24*s,my-6*s,cab[0]+24*s,my+ab),(120,20,30),NEGRO,6*s)
    elif expr in('feliz','malo'): d.arc((cab[0]-34*s,my-30*s,cab[0]+34*s,my+16*s),20,160,8*s)
    elif expr in('triste','miedo','enfado'): d.arc((cab[0]-28*s,my-4*s,cab[0]+28*s,my+34*s),200,340,8*s)
    elif expr=='sorpresa': d.circ(cab[0],my+6*s,14*s,(120,20,30),NEGRO,6*s)
    else: d.line([(cab[0]-18*s,my+4*s),(cab[0]+18*s,my+4*s)],7*s)
    # sombreros
    top=cab[1]-R+12*s
    if sombrero=='mitra':
        d.poly([(cab[0]-62*s,top+8*s),(cab[0]+62*s,top+8*s),(cab[0]+48*s,top-120*s),(cab[0],top-170*s),(cab[0]-48*s,top-120*s)],(250,248,240),NEGRO,7*s)
        d.line([(cab[0],top-160*s),(cab[0],top+4*s)],10*s,(220,170,30)); d.line([(cab[0]-55*s,top-40*s),(cab[0]+55*s,top-40*s)],10*s,(220,170,30))
    elif sombrero=='capucha':
        d.arc((cab[0]-R-6*s,cab[1]-R-6*s,cab[0]+R+6*s,cab[1]+R+6*s),180,360,22*s,(90,60,40))
    return cab

# ---------------- fondos y atrezo ----------------
def fondo_iglesia(d,osc=False):
    d.rect((0,0,W,H),(238,214,170) if not osc else (120,100,80),None)
    for fy in range(0,1300,90):
        for fx in range(-((fy//90)%2)*60,W,120): d.rect((fx+4,fy+4,fx+116,fy+86),None,(205,180,140),3)
    d.rect((390,170,690,620),(120,190,230),NEGRO,10,150); d.line([(540,170),(540,620)],8); d.line([(390,400),(690,400)],8)
    d.rect((0,1300,W,H),(150,40,40),None); d.rect((300,1300,780,H),(200,40,50),None)
    d.line([(0,1300),(W,1300)],10)
def trono(d,x,y):
    d.rect((x-170,y-560,x+170,y),(240,190,40),NEGRO,10,30); d.rect((x-120,y-500,x+120,y-180),(200,40,60),NEGRO,8,20)
    d.rect((x-200,y-240,x+200,y-170),(230,175,30),NEGRO,10,12)
def tumba(d,x,y,txt):
    d.rect((x-150,y-330,x+150,y),(170,170,180),NEGRO,10,0); d.ell((x-150,y-480,x+150,y-180),(170,170,180),NEGRO,10)
    d.rect((x-140,y-330,x+140,y-10),(170,170,180),None); d.text((x,y-250),txt,60,(60,60,70),0)
    d.text((x,y-160),'896',50,(60,60,70),0)
def mosca(d,x,y,t,k):
    a=t*4+k*2.1; d.circ(x+math.cos(a)*90,y+math.sin(a*1.3)*60,9,NEGRO,None)

# ---------------- escenas ----------------
ESTEBAN=dict(sombrero='mitra',ropa=(250,248,240))
def esc_juicio(d,t,l,lt):
    fondo_iglesia(d); trono(d,790,1430)
    stick(d,790,1300,1.15,t,muerto=True,sombrero='mitra',ropa=(250,248,240),cara=(190,215,170),pose='sentado')
    for k in range(3): mosca(d,790,790,t,k)
    stick(d,270,1440,1.3,t,'enfado',pose='señala',habla=hablando(t,l),**ESTEBAN)
def esc_pregunta(d,t,l,lt):
    d.rect((0,0,W,H),(40,40,70),None)
    for k in range(7):
        x=(k*163+t*40)%W; y=300+(k*271)%1000; d.text((x,y),'?',140+k*10,(255,214,0) if k%2 else (90,90,140),0)
    stick(d,540,1420,1.6,t,'malo',pose='abajo',**ESTEBAN)
def esc_tumba(d,t,l,lt):
    d.rect((0,0,W,H),(25,30,60),None); d.circ(850,260,90,(245,240,210),None)
    for k in range(25): d.circ((k*137)%W,(k*89)%700,4,(220,220,255),None)
    d.rect((0,1320,W,H),(60,45,35),None); tumba(d,300,1330,TX['tumba'])
    d.ell((520,1280,1000,1420),(90,65,45),NEGRO,8)
    stick(d,740,1390,1.2,t,'malo',pose='cava',**ESTEBAN); d.line([(880,1180),(980,1450)],14,(120,80,40))
    d.text((540,420),TX['meses'],170,AMARILLO,16)
def esc_trono(d,t,l,lt):
    fondo_iglesia(d); trono(d,540,1500)
    stick(d,540,1380,1.15,t,muerto=True,sombrero='mitra',ropa=(250,248,240),cara=(190,215,170),pose='sentado')
    for k in range(5): mosca(d,540,850,t,k)
    for k,x in enumerate((140,940)):
        stick(d,x,1560,0.75,t,'miedo',pose='cara',sombrero='capucha',ropa=(90,60,40))
def esc_diacono(d,t,l,lt):
    fondo_iglesia(d); trono(d,770,1430)
    stick(d,770,1300,1.15,t,muerto=True,sombrero='mitra',ropa=(250,248,240),cara=(190,215,170),pose='sentado')
    stick(d,280,1440,1.25,t,'miedo',pose='abajo',habla=hablando(t,l),sombrero='capucha',ropa=(90,60,40),mira=1)
    if t-INI[l]>1.5: d.rect((560,420,1010,620),BLANCO,NEGRO,8,40); d.text((785,520),'...',120,NEGRO,0)
def esc_culpable(d,t,l,lt):
    fondo_iglesia(d); trono(d,790,1430)
    stick(d,790,1300,1.15,t,muerto=True,sombrero='mitra',ropa=(250,248,240),cara=(190,215,170),pose='sentado')
    stick(d,270,1440,1.3,t,'enfado',pose='arriba',habla=hablando(t,l),**ESTEBAN)
    k=t-INI[l]
    if k>0.45:
        e=max(1.0,2.2-(k-0.45)*8)
        d.text((540,520),TX['culpable'],170*e,ROJO,16)
def esc_rio(d,t,l,lt):
    d.rect((0,0,W,H),(150,210,240),None); d.circ(160,220,80,(255,230,90),None)
    d.rect((0,1050,W,H),(40,110,190),None)
    for k in range(9):
        y=1100+k*95; d.d.line([(d.S(x),d.S(y+math.sin(x/60+t*3+k)*14)) for x in range(0,W+20,20)],fill=(230,245,255),width=d.S(6))
    k=t-INI[l]; x=200+min(1,k/2.5)*520; y=650+(min(1,k/2.5)**2)*520
    stick(d,x,y,1.0,t,muerto=True,sombrero='mitra',ropa=(250,248,240),cara=(190,215,170),pose='arriba')
    d.text((540,980),TX['rio'],110,BLANCO,12)
def esc_multitud(d,t,l,lt):
    d.rect((0,0,W,H),(250,150,80),None); d.rect((0,1300,W,H),(150,120,90),None)
    for fila,(yy,ss) in enumerate(((1150,0.75),(1330,0.95),(1520,1.15))):
        for k in range(4-fila):
            x=150+k*(W-300)/max(1,3-fila)+(fila*60)
            stick(d,x,yy,ss,t+k,'enfado',pose='antorcha',habla=True)
            fx,fy=x+90*ss,yy-450*ss-120*ss; d.line([(fx,fy),(fx,fy+90*ss)],10*ss,(120,80,40))
            d.circ(fx,fy-20*ss,(26+6*math.sin(t*12+k))*ss,(255,140+int(40*math.sin(t*9+k)),0),None)
def esc_carcel(d,t,l,lt):
    d.rect((0,0,W,H),(90,90,100),None)
    for fy in range(0,1400,100): d.line([(0,fy),(W,fy)],4,(70,70,80))
    d.rect((0,1350,W,H),(60,60,65),None)
    stick(d,540,1420,1.5,t,'miedo',pose='abajo',**ESTEBAN)
    for x in range(90,W,150): d.line([(x,0),(x,1500)],22,(40,40,45))
    d.line([(0,1500),(W,1500)],26,(40,40,45))
def esc_final(d,t,l,lt):
    esc_juicio(d,t,l,lt); d.text((540,430),TX['final'][0],170,AMARILLO,16); d.text((540,600),TX['final'][1],120,BLANCO,12)
ESC={k[4:]:v for k,v in globals().items() if k.startswith('esc_')}

# ---------------- subtítulos ----------------
trozos=[]
for i in range(1,len(L)):
    act=[]
    for p in [p for p in pal if p['linea']==i]:
        act.append(p)
        if len(act)==3 or re.search(r'[.,!?…:]$',p['texto']): trozos.append(act); act=[]
    if act: trozos.append(act)
KEYS={i:norm(l.get('key','')) for i,l in enumerate(L)}
def subtitulo(d,t):
    tr=next((c for c in trozos if c[0]['ini']-0.05<=t<c[-1]['fin']+0.25),None)
    if not tr: return
    k=t-tr[0]['ini']; e=1.0+0.15*max(0,1-k/0.12)
    pals=[p['texto'].upper().strip('…') for p in tr]; s=' '.join(pals)
    tam=120
    while ImageFont.truetype(FUENTE,tam).getlength(s)>960: tam-=4
    f=ImageFont.truetype(FUENTE,int(tam*e)); x=W/2-f.getlength(s)/2; y=1500
    for p,w in zip(tr,pals):
        c=AMARILLO if KEYS[p['linea']] and norm(w).startswith(KEYS[p['linea']][:5]) else BLANCO
        d.text((x,y),w,tam*e,c,12,'lm'); x+=f.getlength(w+' ')

def render(n):
    t=n/FPS; l=linea_en(t); lt=t-INI[l]
    if t>dur-0.6: l=0; lt=t                              # bucle: vuelve a la escena del principio
    im=Image.new('RGB',(W*SS,H*SS)); d=D(im)
    ESC[L[l]['escena']](d,t,l,lt)
    if l==0 and t<FIN[0]:
        e=min(1,0.8+t*1.5); a,b=g['gancho_pantalla']
        def tam(x,t0=150):
            while ImageFont.truetype(FUENTE,t0).getlength(x)>960: t0-=4
            return t0
        d.text((540,230),a,tam(a)*e,AMARILLO,16); d.text((540,400),b,tam(b)*e,BLANCO,16)
    elif t<dur-0.6 and L[l]['escena'] not in('final','culpable'): subtitulo(d,t)
    im=im.resize((W,H),Image.LANCZOS)
    # cámara: empuje lento por escena + temblor en el veredicto
    z=1+0.06*min(1,lt/max(.1,FIN[l]-INI[l])); sx=sy=0
    if L[l]['escena']=='culpable' and 0.45<lt<0.9: sx,sy=np.random.randint(-14,15,2)
    cw,ch=W/z,H/z; sx=max(-(W-cw)/2,min((W-cw)/2,sx)); sy=max(-(H-ch)/2,min((H-ch)/2,sy))
    box=((W-cw)/2+sx,(H-ch)/2+sy,(W+cw)/2+sx,(H+ch)/2+sy)
    return np.asarray(im.resize((W,H),Image.BILINEAR,box=box))

if __name__=='__main__':
    out=f'{P}/final'; os.makedirs(out,exist_ok=True); nombre=os.path.basename(P)
    if len(sys.argv)>2 and sys.argv[2]=='prueba':          # cuadros sueltos para revisar
        ts=[float(x) for x in sys.argv[3:]] or [0.5]+[INI[i]+0.8 for i in range(1,len(L))]
        ims=[Image.fromarray(render(int(t*FPS))).resize((270,480)) for t in ts]
        c=Image.new('RGB',(270*min(6,len(ims)),480*math.ceil(len(ims)/6)))
        for k,im in enumerate(ims): c.paste(im,((k%6)*270,(k//6)*480))
        c.save(f'{out}/prueba.jpg',quality=85); print('prueba',f'{out}/prueba.jpg'); sys.exit()
    ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
        '-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p',f'{out}/_mudo.mp4'],stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for fr in pool.imap(render,range(NF),chunksize=6): ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    cortes=INI[1:]; golpes=[0.0]+[INI[i]+0.45 for i,l in enumerate(L) if l['escena']=='culpable']+[INI[i] for i,l in enumerate(L) if l['escena'] in('carcel','pregunta')]
    ent=['-i',VOZ]; filt=[]; k=1
    for j,c in enumerate(cortes): ent+=['-i',f'{SFX}/swish_soft_{j%2+1}.mp3']; filt.append(f'[{k+1}]adelay={int(max(0,c-0.1)*1000)}:all=1,volume=0.4[s{k}]'); k+=1
    for j,c in enumerate(golpes): ent+=['-i',f'{SFX}/impact_hit_{j%2+1}.mp3']; filt.append(f'[{k+1}]adelay={int(c*1000)}:all=1,volume=0.6[s{k}]'); k+=1
    for i,l in enumerate(L):
        if l['escena']=='tumba': ent+=['-i',f'{SFX}/paper_turn_1.mp3']; filt.append(f'[{k+1}]adelay={int((INI[i]+0.3)*1000)}:all=1,volume=0.5[s{k}]'); k+=1
    # música: base cómica-tensa sintética (bajo pizzicato en Do menor a 120 bpm)
    notas=[65.41,77.78,98.0,77.78,87.31,77.78,65.41,61.74]
    expr='+'.join(f"0.10*sin(2*PI*{f}*t)*exp(-6*mod(t-{k_*0.5},4))*between(mod(t,4),{k_*0.5},{k_*0.5+0.49})" for k_,f in enumerate(notas))
    filt.append(f"aevalsrc='{expr}':s=44100:d={dur+0.5}[mu]")
    mezcla=''.join(f'[s{j}]' for j in range(1,k))
    filt.append(f'[1]volume=1.0[v];[v]{mezcla}[mu]amix=inputs={k+1}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5[a]')
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'{out}/_mudo.mp4',*ent,'-filter_complex',';'.join(filt),
        '-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-ar','44100','-shortest',f'{out}/{nombre}.mp4'],check=True)
    os.remove(f'{out}/_mudo.mp4')
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'{out}/{nombre}.mp4','-vf','fps=1,scale=216:384,tile=8x6',f'{out}/{nombre}-hoja.jpg'])
    print('OK',f'{out}/{nombre}.mp4',round(dur,1),'s')
