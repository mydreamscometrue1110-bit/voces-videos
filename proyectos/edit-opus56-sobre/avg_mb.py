import sys,glob,numpy as np
from PIL import Image
src,dst=sys.argv[1],sys.argv[2]
for i in range(150):
    fs=sorted(glob.glob(f'{src}/{i:05d}_*.png'))
    a=sum(np.asarray(Image.open(f).convert('RGB'),np.float32) for f in fs)/len(fs)
    Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(f'{dst}/{i:05d}.jpg',quality=95)
print('ok')
