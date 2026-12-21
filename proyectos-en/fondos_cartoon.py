# Fondos pintados estilo dibujo animado 2D (sin personas) con SDXL-Turbo local, para el motor stickman.
# Uso: python3 fondos_cartoon.py <proyecto>   (lee g['fondos'] = {nombre: prompt corto})
import json,sys,os,time,torch
from diffusers import AutoPipelineForText2Image
P=sys.argv[1]; g=json.load(open(f'{P}/guion.json')); os.makedirs(f'{P}/fondos',exist_ok=True)
torch.set_num_threads(4)
pipe=AutoPipelineForText2Image.from_pretrained('stabilityai/sdxl-turbo',torch_dtype=torch.float32)
for k,(n,pr) in enumerate(g['fondos'].items()):
    out=f'{P}/fondos/{n}.webp'
    if os.path.exists(out): continue
    t0=time.time()
    im=pipe(prompt='2d cartoon background art, empty scene, no people, flat painted animation background, soft colors, '+pr,
             num_inference_steps=4,guidance_scale=0.0,width=576,height=1024,generator=torch.Generator().manual_seed(int(os.environ.get('SEED','7'))+k)).images[0]
    im.save(out); print('OK',n,round(time.time()-t0),'s',flush=True)
