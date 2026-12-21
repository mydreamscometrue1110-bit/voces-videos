# Monta un Short vertical 1080x1920 a partir de guion.json + voz + una imagen por línea.
# - Zoom lento (Ken Burns) en cada imagen y un "punch-in" a mitad de las líneas largas (cortes cada ~2 s).
# - Gancho: texto ENORME arriba mientras dura la línea 0 (sin subtítulos debajo).
# - Después: subtítulos de 1-3 palabras sincronizados con Whisper; la palabra "key" de cada línea en amarillo.
# - Sonido: voz + whoosh en cada corte + golpe en el gancho y en los giros + zumbido grave de fondo.
# Uso: python3 montar_short.py <proyecto> [--borrador]
import json,sys,os,re,unicodedata,difflib,subprocess,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from multiprocessing import Pool

P=sys.argv[1].rstrip('/'); BORRADOR='--borrador' in sys.argv
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTE=f'{RAIZ}/fuentes/Anton-Regular.ttf'; SFX=f'{RAIZ}/sfx/biblioteca'
W,H,FPS=1080,1920,30
g=json.load(open(f'{P}/guion.json')); L=g['lineas']
VOZ=f'{P}/toma-es.mp3' if os.path.exists(f'{P}/toma-es.mp3') else f'{P}/toma-en.mp3'
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',VOZ],capture_output=True,text=True).stdout)
NF=int(dur*FPS)+FPS//2
AMARILLO=(255,214,0); BLANCO=(255,255,255)

# ---------- 1. tiempos por palabra (Whisper alineado con el texto del guion) ----------
norm=lambda s:re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',s.lower()).encode('ascii','ignore').decode()).replace('v','b')
cache=f'{P}/palabras-montaje.json'
if os.path.exists(cache) and os.path.getmtime(cache)>os.path.getmtime(VOZ): pal=json.load(open(cache))
else:
    from faster_whisper import WhisperModel
    m=WhisperModel('small',compute_type='int8')
    a16=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',VOZ,'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True).stdout,np.int16).astype(np.float32)/32768
    seg,_=m.transcribe(a16,language='es' if 'es' in VOZ else 'en',word_timestamps=True)
    oidas=[(w.word.strip(),w.start,w.end) for s in seg for w in s.words]
    # palabras del guion (texto visible), con su línea
    guion=[(i,t) for i,l in enumerate(L) for t in l['texto'].replace('…',' … ').split() if norm(t)]
    a=[norm(x[1]) for x in guion]; b=[norm(x[0]) for x in oidas]
    tiempos=[None]*len(guion)
    for blk in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks():
        for k in range(blk.size): tiempos[blk.a+k]=oidas[blk.b+k][1:]
    # números: "337" en guion = "337" oído normalmente; los que no casen se interpolan
    idx=[k for k,t in enumerate(tiempos) if t]
    for k in range(len(tiempos)):
        if tiempos[k] is None:
            prev=max([j for j in idx if j<k],default=None); nxt=min([j for j in idx if j>k],default=None)
            t0=tiempos[prev][1] if prev is not None else 0.0; t1=tiempos[nxt][0] if nxt is not None else dur
            n0=prev if prev is not None else -1; n1=nxt if nxt is not None else len(tiempos)
            f0=(k-n0)/(n1-n0); f1=(k-n0+1)/(n1-n0); tiempos[k]=(t0+(t1-t0)*f0,t0+(t1-t0)*f1)
    pal=[{'linea':i,'texto':t,'ini':round(tiempos[k][0],3),'fin':round(tiempos[k][1],3)} for k,(i,t) in enumerate(guion)]
    json.dump(pal,open(cache,'w'),ensure_ascii=False,indent=1)
ini_linea=[min(p['ini'] for p in pal if p['linea']==i) for i in range(len(L))]
ini_linea[0]=0.0
fin_linea=ini_linea[1:]+[dur+0.5]

# ---------- 2. imágenes ----------
def ruta_img(i):
    for f in (f'{P}/imagenes/linea{i:02d}.webp',f'{P}/imagenes/linea{i:02d}-sdxl.webp'):
        if os.path.exists(f): return f
    if not BORRADOR: sys.exit(f'Falta {f}. Usa --borrador para montar con imágenes repetidas.')
    hay=sorted({int(x[5:7]) for x in os.listdir(f'{P}/imagenes') if re.match(r'linea\d\d(-sdxl)?\.webp',x)})
    if not hay: sys.exit('No hay ninguna imagen')
    return ruta_img(min(hay,key=lambda j:abs(j-i)))

# planos: cada línea es un plano; si dura > 3.2 s, se parte en dos (segundo = punch-in con otro encuadre)
planos=[]
for i in range(len(L)):
    a,b=ini_linea[i],fin_linea[i]
    if b-a>3.2: m=(a+b)/2; planos+= [(a,m,i,0),(m,b,i,1)]
    else: planos.append((a,b,i,0))
# bucle: el último plano repite la imagen del primero
ULTIMA_IMG_ES_LA_PRIMERA=True

_cache_img={}
def base(i):
    if i not in _cache_img:
        im=Image.open(ruta_img(i)).convert('RGB'); r=max(W/im.width,H/im.height)*1.0
        _cache_img[i]=im.resize((math.ceil(im.width*r),math.ceil(im.height*r)),Image.LANCZOS)
    return _cache_img[i]

def fotograma_fondo(t):
    a,b,i,sub=next((p for p in planos if p[0]<=t<p[1]),planos[-1])
    if ULTIMA_IMG_ES_LA_PRIMERA and t>dur-1.0: i=0       # el final enlaza con el principio (bucle)
    im=base(i); u=min(1,(t-a)/max(.01,b-a))
    z0,z1=(1.0,1.10) if sub==0 else (1.18,1.26)        # zoom lento; el segundo plano entra más cerca
    if i%2: z0,z1=z1,z0                                 # alterna acercar / alejar
    z=z0+(z1-z0)*(u*u*(3-2*u))
    cw=im.width/z; ch=cw*H/W
    if ch>im.height: ch=im.height; cw=ch*W/H
    # encuadre: arriba-centro (las caras van en la mitad de arriba), deriva lateral leve
    cx=im.width/2+(1 if sub else -1)*(im.width-cw)*0.25*(u-.5); cy=ch/2+(im.height-ch)*0.30
    box=(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2)
    return im.resize((W,H),Image.BILINEAR,box=box)

# capa fija: degradado arriba y abajo para leer el texto
grad=Image.new('L',(1,H))
for y in range(H):
    d=max(0,(520-y)/520)*0.75 + max(0,(y-1150)/770)*0.85
    grad.putpixel((0,y),int(255*min(1,d)))
SOMBRA=Image.new('RGB',(W,H),(0,0,0)); MASCARA=grad.resize((W,H))

def texto(dr,xy,s,tam,color,trazo=10,anchor='mm',escala=1.0):
    f=ImageFont.truetype(FUENTE,int(tam*escala))
    dr.text(xy,s,font=f,fill=color,stroke_width=int(trazo*escala),stroke_fill=(0,0,0),anchor=anchor)

def ajustar(s,tam,ancho=980):
    f=ImageFont.truetype(FUENTE,tam)
    while f.getlength(s)>ancho and tam>40: tam-=4; f=ImageFont.truetype(FUENTE,tam)
    return tam

# subtítulos: trozos de 1-3 palabras dentro de cada línea (cortando en signos de puntuación)
trozos=[]
for i in range(1,len(L)):
    ps=[p for p in pal if p['linea']==i]; act=[]
    for p in ps:
        act.append(p)
        if len(act)==3 or re.search(r'[.,!?…:]$',p['texto']):
            trozos.append(act); act=[]
    if act: trozos.append(act)
KEYS={i:norm(l.get('key','')) for i,l in enumerate(L)}
gancho=g.get('gancho_pantalla') or ['337 DÍAS','DEFENDIENDO UNA IGLESIA']

def render(n):
    t=n/FPS; im=fotograma_fondo(t)
    im=Image.composite(SOMBRA,im,MASCARA); dr=ImageDraw.Draw(im)
    if t<fin_linea[0]:
        e=min(1,0.82+t*1.2)                            # entra con un pequeño golpe de escala
        texto(dr,(W/2,300),gancho[0],ajustar(gancho[0],230),AMARILLO,14,escala=e)
        texto(dr,(W/2,470),gancho[1],ajustar(gancho[1],100),BLANCO,9,escala=e)
    else:
        tr=next((c for c in trozos if c[0]['ini']-0.05<=t<(c[-1]['fin']+0.25)),None)
        if tr:
            k=t-tr[0]['ini']; e=1.0+0.12*max(0,1-k/0.12)       # "pop" al aparecer
            s=' '.join(p['texto'].upper().strip('…') for p in tr)
            tam=ajustar(s,118); f=ImageFont.truetype(FUENTE,int(tam*e))
            x=W/2-f.getlength(s)/2; y=1330
            for p in tr:
                w=p['texto'].upper().strip('…')
                hablando=p['ini']<=t<p['fin']+0.1
                c=AMARILLO if (norm(w)==KEYS[p['linea']] or (KEYS[p['linea']] and norm(w).startswith(KEYS[p['linea']][:5]))) else BLANCO
                dr.text((x,y),w,font=f,fill=c,stroke_width=int(11*e),stroke_fill=(0,0,0),anchor='lm')
                x+=f.getlength(w+' ')
    return np.asarray(im)

if __name__=='__main__':
    out=f'{P}/final'; os.makedirs(out,exist_ok=True); nombre=os.path.basename(P)
    # ---------- 3. vídeo ----------
    ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
        '-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p',f'{out}/_mudo.mp4'],stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for fr in pool.imap(render,range(NF),chunksize=8): ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    # ---------- 4. sonido ----------
    cortes=[p[0] for p in planos[1:]]
    golpes=[0.0]+[ini_linea[i] for i,l in enumerate(L) if l.get('golpe')]
    ent=['-i',VOZ]; filt=[]; k=1
    for j,c in enumerate(cortes):
        ent+=['-i',f'{SFX}/whoosh_fast_{j%2+1}.mp3']; filt.append(f'[{k+1}]adelay={int(max(0,c-0.15)*1000)}:all=1,volume=0.32[s{k}]'); k+=1
    for j,c in enumerate(golpes):
        ent+=['-i',f'{SFX}/impact_hit_{j%2+1}.mp3']; filt.append(f'[{k+1}]adelay={int(c*1000)}:all=1,volume=0.55[s{k}]'); k+=1
    # zumbido grave de tensión (generado: 55 Hz + 82.5 Hz con trémolo lento)
    filt.append(f"aevalsrc='0.05*sin(2*PI*55*t)*(0.7+0.3*sin(2*PI*0.25*t))+0.03*sin(2*PI*82.5*t)':s=44100:d={dur+0.5}[dr]")
    mezcla=''.join(f'[s{j}]' for j in range(1,k))
    filt.append(f'[1]volume=1.0[v];[v]{mezcla}[dr]amix=inputs={k+1}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5[a]')
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'{out}/_mudo.mp4',*ent,'-filter_complex',';'.join(filt),
        '-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-ar','44100','-shortest',f'{out}/{nombre}.mp4'],check=True)
    os.remove(f'{out}/_mudo.mp4')
    # ---------- 5. hoja de revisión: 1 cuadro por segundo ----------
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'{out}/{nombre}.mp4','-vf','fps=1,scale=216:384,tile=8x6',f'{out}/{nombre}-hoja.jpg'])
    print('OK',f'{out}/{nombre}.mp4',round(dur,1),'s')
