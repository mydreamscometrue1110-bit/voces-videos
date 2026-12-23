# Miniatura 9:16 del Short de Olga de Kiev. Uso: python3 miniatura_olga.py historia-es-olga
import sys
_a=sys.argv[:]; __file__=__file__
exec(open(__file__.replace('miniatura_olga.py','stickman.py')).read().split("if __name__=='__main__':")[0])
im=Image.new('RGB',(W*SS,H*SS)); d=D(im); pintado(d,'aldea')
for k in range(12): llama(d,(k*157)%(W+100)-20,1150+(k*211)%500,1.6,0.3,k)
velo(d,(200,40,0),90)
for k in range(5): pajaro(d,140+k*200,820+(k%2)*120,1.3,0.2*k,k,fuego=True)
stick(d,540,1820,1.7,0.3,'malo',pose='abajo',**OLGA)
def tam(x,t0=260):
    while ImageFont.truetype(FUENTE,t0).getlength(x)>1000: t0-=4
    return t0
a,b=g['miniatura']['texto']
d.text((540,230),a,tam(a),AMARILLO,18); d.text((540,230+tam(a)*0.9),b,tam(b),BLANCO,18)
im=im.resize((W,H),Image.LANCZOS); im.paste((0,0,0),(0,0),VIG); im.save(f'{P}/final/miniatura.jpg',quality=92); print('ok')
