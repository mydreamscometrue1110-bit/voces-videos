import json,sys,os,time,torch
from diffusers import AutoPipelineForText2Image
P=sys.argv[1]; solo=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 else None
g=json.load(open(f'{P}/guion.json'))
torch.set_num_threads(4)
pipe=AutoPipelineForText2Image.from_pretrained('stabilityai/sdxl-turbo',torch_dtype=torch.float32)
neg="steel helmet, modern rifle, machine gun, camouflage, text, letters, watermark, blurry, deformed hands, extra fingers"
for i,l in enumerate(g['lineas']):
    out=f'{P}/imagenes/linea{i:02d}.webp'
    if os.path.exists(out.replace('.webp','-sdxl.webp')): continue
    if (solo and i not in solo) or os.path.exists(out): continue
    t0=time.time()
    im=pipe(prompt='cinematic film still, dramatic lighting, realistic, '+l['imagen_corta'],negative_prompt=neg,num_inference_steps=4,guidance_scale=0.0,width=576,height=1024,
            generator=torch.Generator().manual_seed(int(os.environ.get("SEED","200"))+i)).images[0]
    im.save(out.replace('.webp','-sdxl.webp')); print('OK',i,round(time.time()-t0),'s',flush=True)
