# Escenas del Short "Olga de Kiev" para stickman.py (se cargan con "escenas": "escenas_olga.py" en el guion).
# Se ejecuta dentro de stickman.py: usa D, stick, pintado, TX, INI, FIN, hablando, W, H, colores...
TX.setdefault('venganza','VENGANZA'); TX.setdefault('igor','ÍGOR'); TX.setdefault('cinco_mil','5.000')
TX.setdefault('final',['OLGA','DE KIEV']); TX.setdefault('santa','¡ES SANTA!')

OLGA=dict(sombrero='corona',ropa=(170,30,50),pelo=(235,195,90),mujer=True)
DREV=dict(sombrero='gorro',barba=(110,80,50),ropa=(120,95,65))
SOLD=dict(sombrero='casco',ropa=(80,95,125))
IGOR=dict(sombrero='corona',barba=(160,110,60),ropa=(60,80,150))
MARRON=(110,70,40)

def velo(d,c,a):                                      # tinte de color semitransparente sobre todo el cuadro
    d.im.paste(c,(0,0,d.S(W),d.S(H)),Image.new('L',(d.S(W),d.S(H)),a))

def contador(d,n):                                     # marcador de venganzas, arriba a la derecha
    d.rect((W-400,70,W-40,190),(200,25,35),NEGRO,8,24)
    d.text((W-220,130),f"{TX['venganza']} {n}/4",62,BLANCO,6)

def llama(d,x,y,s,t,k=0):
    for j,c in enumerate(((220,40,20),(255,140,0),(255,225,80))):
        h=(150-j*40)*s*(1+0.18*math.sin(t*14+k*1.7+j)); a=(60-j*16)*s
        d.poly([(x-a,y),(x-a*0.6,y-h*0.5),(x+math.sin(t*9+k)*a*0.4,y-h),(x+a*0.6,y-h*0.5),(x+a,y)],c,None)

def pajaro(d,x,y,s,t,k=0,c=(150,150,165),fuego=False):
    ala=math.sin(t*16+k)*40*s
    d.poly([(x-10*s,y),(x-60*s,y-30*s-ala),(x+20*s,y-6*s)],osc(c,0.8),NEGRO,4*s)
    d.ell((x-45*s,y-20*s,x+45*s,y+22*s),c,NEGRO,5*s); d.circ(x+40*s,y-18*s,20*s,c,NEGRO,5*s)
    d.poly([(x+56*s,y-22*s),(x+80*s,y-14*s),(x+56*s,y-8*s)],(240,170,40),NEGRO,3*s); d.circ(x+46*s,y-22*s,5*s,NEGRO,None)
    if fuego: llama(d,x-30*s,y+40*s,0.45*s,t,k)

def esc_palacio(d,t,l,lt):
    pintado(d,'salon') or d.rect((0,0,W,H),(120,80,50),None)
    for k,x in enumerate((110,970)): llama(d,x,1380,1.0,t,k); d.rect((x-30,1380,x+30,1560),(90,70,50),NEGRO,6)
    stick(d,540,1560,1.55,t,'malo',pose='abajo',**OLGA)

def esc_pajaros(d,t,l,lt):
    pintado(d,'noche') or d.rect((0,0,W,H),(30,30,70),None)
    for k in range(7):
        x=(k*170+lt*220)%(W+200)-100; y=620+(k*137)%600+math.sin(t*3+k)*20
        pajaro(d,x,y,1.5+0.3*(k%3),t,k)
    for k in range(4): d.text(((k*290+120)%W,450+(k*331)%900),'?',150,AMARILLO if k%2 else (150,150,220),0)

def esc_arboles(d,t,l,lt):
    pintado(d,'bosque') or d.rect((0,0,W,H),(170,200,140),None)
    for k in (-1,1):                                    # dos abedules doblados hacia el centro
        x0=540+k*430; d.line([(x0,1560),(x0-k*40,1250),(x0-k*170,980),(540+k*70,900)],40,(245,245,235)); d.line([(x0,1560),(x0-k*40,1250),(x0-k*170,980),(540+k*70,900)],8,NEGRO)
        for j in range(4): d.line([(x0-k*(20+j*40),1450-j*140),(x0-k*(50+j*40),1440-j*140)],8,NEGRO)
        d.line([(540+k*70,900),(540+k*95,1150)],5,MARRON)            # cuerda
    stick(d,540,1560,1.15,t,'miedo',pose='arriba',**IGOR)
    d.text((540,700),TX['igor'],130,AMARILLO,12)
    for k,x in enumerate((150,930)): stick(d,x,1640,0.85,t+k,'malo',pose='señala' if k==0 else 'abajo',**DREV)

def esc_propuesta(d,t,l,lt):
    pintado(d,'salon') or d.rect((0,0,W,H),(120,80,50),None)
    stick(d,760,1540,1.4,t,'enfado',pose='abajo',**OLGA)
    stick(d,250,1640,0.95,t,'feliz',pose='señala',habla=hablando(t,l),**DREV)
    d.circ(400,1170,26,None,(245,200,40),10); d.circ(400,1140,10,(120,220,255),NEGRO,3)          # anillo
    k=lt; xh=540; yh=760
    def corazon(x,y,r):
        d.circ(x-r*0.5,y-r*0.3,r*0.55,(230,40,80),None); d.circ(x+r*0.5,y-r*0.3,r*0.55,(230,40,80),None)
        d.poly([(x-r*1.03,y-r*0.1),(x+r*1.03,y-r*0.1),(x,y+r)],(230,40,80),None)
    if k<1.6: corazon(xh,yh,110)
    else:                                                # corazón partido en dos mitades que se separan
        sep=min(80,(k-1.6)*160); corazon(xh,yh+sep*0.5,110)
        d.line([(xh,yh-90),(xh+25,yh-20),(xh-20,yh+30),(xh+10,yh+110)],16,NEGRO)

def esc_fosa(d,t,l,lt):
    pintado(d,'campo') or d.rect((0,0,W,H),(160,190,210),None)
    d.rect((0,1300,W,H),(120,90,55),None); d.line([(0,1300),(W,1300)],8)
    d.ell((90,1330,990,1700),(55,40,25),NEGRO,10)
    d.poly([(170,1420),(910,1420),(820,1560),(260,1560)],(150,95,45),NEGRO,9)                    # barco
    d.line([(170,1420),(110,1340)],14,(150,95,45)); d.line([(910,1420),(970,1340)],14,(150,95,45))
    for k in range(4): stick(d,330+k*140,1440,0.55,t+k,'miedo',pose='arriba',suelo=False,**DREV)
    nivel=min(1,lt/max(1,FIN[l]-INI[l]))                  # la tierra va tapándolos
    yt=1700-nivel*420; d.ell((90,yt-60,990,1700+40),(120,90,55),None) if nivel>0.05 else None
    for k in range(16):
        x=200+(k*53)%700; y=900+((t*700+k*97)%500); d.circ(x,y,10+k%3*4,(120,90,55),NEGRO,3)
    for k,x in enumerate((70,1010)): stick(d,x,1360,0.8,t+k,'malo',pose='cava',**SOLD)
    contador(d,1)

def esc_banio(d,t,l,lt):
    pintado(d,'aldea') or d.rect((0,0,W,H),(170,200,220),None)
    x0,y0=240,1540
    for j in range(9): d.rect((x0,y0-60-j*55,x0+600,y0-j*55),(150,100,55),NEGRO,6,26)            # troncos
    d.poly([(x0-60,y0-555),(x0+660,y0-555),(x0+300,y0-800)],(110,70,40),NEGRO,8)
    d.rect((x0+230,y0-300,x0+370,y0-5),(90,60,35),NEGRO,6); d.line([(x0+200,y0-160),(x0+400,y0-140)],22,(70,45,25))  # puerta atrancada
    d.rect((x0+60,y0-420,x0+180,y0-320),(40,30,30),NEGRO,6)
    for k,e in enumerate((x0+95,x0+145)): d.circ(e,y0-380,16,BLANCO,NEGRO,4); d.circ(e,y0-376,6,NEGRO,None)   # ojos asustados en la ventana
    fuerza=min(1,max(0,(lt-1.0)/2.0))
    if fuerza>0:
        for k in range(7): llama(d,x0+40+k*90,y0-500+((k*37)%60),0.9+fuerza*1.4,t,k)
        velo(d,(255,90,0),int(50*fuerza))
    stick(d,960,1640,0.9,t,'malo',pose='antorcha',**SOLD); llama(d,1040,1095,0.5,t,9)
    contador(d,2)

def esc_banquete(d,t,l,lt):
    pintado(d,'banquete') or d.rect((0,0,W,H),(230,150,90),None)
    for k,x in enumerate((200,420,640)):
        sw=math.sin(t*3+k)*25
        stick(d,x+sw,1450,0.9,t+k,'feliz',pose='arriba',habla=True,borracho=True,**DREV)
        d.rect((x+sw+70,1000+k*10,x+sw+120,1080+k*10),(200,150,60),NEGRO,5,6)                     # jarra
    d.rect((60,1330,1020,1400),(120,75,40),NEGRO,8,10); d.line([(120,1400),(120,1560)],14); d.line([(960,1400),(960,1560)],14)
    stick(d,890,1520,1.15,t,'malo',pose='señala',**OLGA)
    dl=FIN[l]-INI[l]
    if lt>dl*0.55:
        for k,x in enumerate((80,1000)): stick(d,x,1700,0.95,t,'enfado',pose='arriba',**SOLD)
        d.text((540,520),TX['cinco_mil'],220*max(1,1.6-(lt-dl*0.55)*4),ROJO,16)
    contador(d,3)

def esc_palomas(d,t,l,lt):
    pintado(d,'aldea') or d.rect((0,0,W,H),(170,200,220),None)
    stick(d,800,1560,1.3,t,'malo',pose='abajo',**OLGA)
    for k,x in enumerate((150,360)):
        stick(d,x,1600,0.9,t+k,'triste',pose='señala',**DREV)
        pajaro(d,x+170,1060+k*30,0.9,t,k,(150,150,165) if k==0 else (150,110,70))
    n=min(12,int(lt*5))
    for k in range(n): pajaro(d,620+(k%4)*70,1500-(k//4)*60,0.55,t,k,(150,150,165) if k%2 else (150,110,70))
    contador(d,4)

def esc_ciudad(d,t,l,lt):
    pintado(d,'aldea') or d.rect((0,0,W,H),(90,60,60),None)
    fuerza=min(1,lt/2.0)
    for k in range(14): llama(d,(k*157)%(W+100)-20,1000+(k*211)%600,0.6+fuerza*1.2,t,k)
    velo(d,(200,40,0),int(40+70*fuerza))
    for k in range(8):
        x=W+100-((lt*420+k*170)%(W+300)); y=500+(k*113)%500+math.sin(t*4+k)*25
        pajaro(d,x,y,1.3,t,k,fuego=True)

def esc_santa(d,t,l,lt):
    pintado(d,'iglesia_oro') or d.rect((0,0,W,H),(240,200,120),None)
    stick(d,540,1620,1.5,t,'feliz',pose='abajo',aureola=True,**OLGA)
    d.text((540,260),TX['final'][0],190,AMARILLO,16); d.text((540,430),TX['final'][1],120,BLANCO,12)
    if lt>(FIN[l]-INI[l])*0.6: d.text((540,1700),TX['santa'],150*max(1,1.5-(lt-(FIN[l]-INI[l])*0.6)*4),AMARILLO,14)

def esc_gancho(d,t,l,lt):                               # fotograma 0: lo más fuerte de la historia
    esc_ciudad(d,t,l,lt+2.0)
    stick(d,540,1640,1.45,t,'malo',pose='abajo',**OLGA)
