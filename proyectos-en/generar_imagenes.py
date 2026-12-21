# Genera una imagen vertical 9:16 por línea del guion (campo "imagen" + "estilo_imagenes")
# con el Space gratuito de Hugging Face mcp-tools/Qwen-Image-Fast. Salta las que ya existen.
import json,os,sys,shutil,time
from gradio_client import Client
P=sys.argv[1]; g=json.load(open(f'{P}/guion.json')); os.makedirs(f'{P}/imagenes',exist_ok=True)
c=Client('mcp-tools/Qwen-Image-Fast')
for i,l in enumerate(g['lineas']):
    out=f'{P}/imagenes/linea{i:02d}.webp'
    if os.path.exists(out) or not l.get('imagen'): continue
    prompt=f"{g.get('estilo_imagenes','')} {l['imagen']}"
    for intento in range(3):
        try:
            r=c.predict(prompt=prompt,aspect_ratio='9:16',guidance_scale=1,num_inference_steps=8,randomize_seed=False,seed=100+i,api_name='/generate_image')
            f=r[0] if isinstance(r,(list,tuple)) else r; f=f.get('path',f) if isinstance(f,dict) else f
            shutil.copy(f,out); print('OK',out); break
        except Exception as e:
            print('fallo',i,str(e)[:200]); time.sleep(20)
