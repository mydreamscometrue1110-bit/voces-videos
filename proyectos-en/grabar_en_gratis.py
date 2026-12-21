# Graba la voz inglesa GRATIS y en local con Kokoro (Apache-2.0), sin ElevenLabs.
# NO es la voz de Brian: es la mezcla de Kokoro más parecida (70% am_michael + 30% am_onyx;
# similitud de hablante con Brian 0.36, frente a 0.87 entre dos clips de Brian).
# Requiere: pip install kokoro-onnx soundfile; ficheros kokoro-v1.0.onnx y voices-v1.0.bin
# (github.com/thewh1teagle/kokoro-onnx/releases, model-files-v1.0) en la carpeta indicada por KOKORO_DIR.
import json,os,sys,subprocess,soundfile as sf,numpy as np
from kokoro_onnx import Kokoro
P=sys.argv[1]; D=os.environ.get('KOKORO_DIR','kok')
k=Kokoro(f'{D}/kokoro-v1.0.onnx',f'{D}/voices-v1.0.bin')
voz=.7*k.get_voice_style('am_michael')+.3*k.get_voice_style('am_onyx')
g=json.load(open(f'{P}/guion.json')); sil=np.zeros(int(24000*g.get('pausa_s',.2)),np.float32); partes=[]
for l in g['lineas']:
    a,sr=k.create(l['tts'],voice=voz,speed=1.0,lang='en-us'); partes+= [a.astype(np.float32),sil]
sf.write(f'{P}/toma-en.wav',np.concatenate(partes),24000)
subprocess.run(['ffmpeg','-v','error','-y','-i',f'{P}/toma-en.wav','-ar','44100','-b:a','128k',f'{P}/toma-en.mp3'],check=True)
os.remove(f'{P}/toma-en.wav'); print('OK',P)
