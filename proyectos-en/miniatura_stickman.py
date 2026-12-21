# Miniatura 9:16 para el Short stickman: estallido, los dos papas en grande y ≤3 palabras.
# Uso: python3 miniatura_stickman.py <proyecto> "LINEA 1" "LINEA 2"
import sys,math
__file__=__file__; _a=sys.argv[:]; sys.argv=[sys.argv[0],_a[1]]
exec(open(__file__.replace('miniatura_stickman.py','stickman.py')).read().split("if __name__=='__main__':")[0])
l1,l2=_a[2],_a[3]
im=Image.new('RGB',(W*SS,H*SS)); d=D(im); fondo_iglesia(d)
for j in range(16):
    a0=j*math.pi/8; d.poly([(540,1000),(540+math.cos(a0)*1400,1000+math.sin(a0)*1400),(540+math.cos(a0+0.2)*1400,1000+math.sin(a0+0.2)*1400)],(255,225,110) if j%2 else (255,160,50),None)
trono(d,700,1700); stick(d,700,1540,1.55,0.3,**FORMOSO)
for k in range(4): mosca(d,700,920,0.4*k,k)
stick(d,240,1800,1.45,0.2,'enfado',pose='señala',habla=True,**ESTEBAN)
def tam(x,t0=240):
    while ImageFont.truetype(FUENTE,t0).getlength(x)>1000: t0-=4
    return t0
d.text((540,200),l1,tam(l1),AMARILLO,18); d.text((540,200+tam(l1)*0.95),l2,tam(l2),BLANCO,18)
im=im.resize((W,H),Image.LANCZOS); im.paste((0,0,0),(0,0),VIG)
im.save(f'{P}/final/miniatura.jpg',quality=92); print(f'{P}/final/miniatura.jpg')
