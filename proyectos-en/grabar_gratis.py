# Voz española GRATIS y local: Chatterbox Multilingual (MIT), exageración 0.8, con referencia de timbre
# generada por Kokoro em_alex (voz sintética propia: sin derechos de terceros). Graba línea a línea,
# comprueba cada una con Whisper y la repite (otra semilla) si no coincide con el guion.
import json,sys,re,unicodedata,difflib,subprocess,numpy as np,torch,torchaudio,librosa
from faster_whisper import WhisperModel
import os
P=sys.argv[1]; EX=0.8
REHACER={int(x) for x in sys.argv[2].split(',')} if len(sys.argv)>2 else None  # p.ej. 8 o 3,8: solo esas líneas
os.makedirs(f'{P}/audio',exist_ok=True)
g=json.load(open(f'{P}/guion.json')); EN=g.get('idioma')=='en'
ref=f'{P}/referencia-voz.wav' if os.path.exists(f'{P}/referencia-voz.wav') else f'{P}/referencia-voz-kokoro-alex.wav'
EX=float(os.environ.get('EXAGERACION','1.0' if EN else '0.8')); LANG='en' if EN else 'es'; SAL='toma-en' if EN else 'toma-es'
if EN:
    from chatterbox.tts import ChatterboxTTS; m=ChatterboxTTS.from_pretrained(device='cpu'); gen=lambda t:m.generate(t,audio_prompt_path=ref,exaggeration=EX,cfg_weight=0.35)
else:
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS; m=ChatterboxMultilingualTTS.from_pretrained(device='cpu'); gen=lambda t:m.generate(t,language_id='es',audio_prompt_path=ref,exaggeration=EX,cfg_weight=0.3)
W=WhisperModel('small',compute_type='int8')
norm=lambda s:re.sub(r'[^a-z0-9 ]','',unicodedata.normalize('NFKD',s.lower()).encode('ascii','ignore').decode()).replace('v','b')
partes=[]; pausa=np.zeros(int(m.sr*g.get('pausa_s',.12)),np.float32); informe=[]
for i,l in enumerate(g['lineas']):
    cache=f'{P}/audio/linea{i:02d}.npy'
    if REHACER is not None and i not in REHACER and os.path.exists(cache):
        w=np.load(cache); partes+=[w,pausa]; continue
    mejor=None
    for intento in range(int(os.environ.get('INTENTOS','4'))):
        torch.manual_seed(1000*i+intento+int(os.environ.get('SEMILLA','0')))
        w=gen(l['tts']).squeeze().numpy()
        a16=librosa.resample(w,orig_sr=m.sr,target_sr=16000)
        oido=' '.join(s.text for s in W.transcribe(a16,language=LANG)[0])
        r=difflib.SequenceMatcher(None,norm(oido),norm(l['texto'])).ratio()
        if not mejor or r>mejor[0]: mejor=(r,w,oido)
        if r>=float(os.environ.get('UMBRAL','0.9')): break
    informe.append({'linea':i,'parecido':round(mejor[0],3),'oido':mejor[2].strip()}); print(i,round(mejor[0],3),mejor[2].strip())
    # recorta silencios del principio/final de cada línea para que vaya seguida
    w,_=librosa.effects.trim(mejor[1],top_db=35); np.save(cache,w); partes+=[w,pausa]
au=np.concatenate(partes)
torchaudio.save(f'{P}/{SAL}.wav',torch.tensor(au)[None],m.sr)
subprocess.run(['ffmpeg','-v','error','-y','-i',f'{P}/{SAL}.wav','-af','acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-14:TP=-1.5','-ar','44100','-b:a','160k',f'{P}/{SAL}.mp3'],check=True)
subprocess.run(['rm',f'{P}/{SAL}.wav'])
v=f'{P}/voz-verificacion.json'; ant={d['linea']:d for d in (json.load(open(v)) if os.path.exists(v) else [])}
for d in informe: ant[d['linea']]=d
json.dump([ant[k] for k in sorted(ant)],open(v,'w'),ensure_ascii=False,indent=1)
