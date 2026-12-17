# Graba la voz inglesa (Brian, eleven_v4) de un guion. La clave la pone el proxy.
import json,sys,urllib.request,urllib.error
P=sys.argv[1]; g=json.load(open(f'{P}/guion.json'))
txt=" ".join(l['tts'] for l in g['lineas'])
H={'xi-api-key':'relleno','Content-Type':'application/json'}
for host in ['api.us.elevenlabs.io','api.elevenlabs.io']:
  s=json.load(urllib.request.urlopen(urllib.request.Request(f'https://{host}/v1/user/subscription',headers=H)))
  left=s['character_limit']-s['character_count']; print(host,'quedan',left,'necesito',len(txt))
  if left<len(txt): continue
  body={'text':txt,'model_id':'eleven_v4','language_code':'en','voice_settings':{'stability':.5,'similarity_boost':.85}}
  r=urllib.request.Request(f'https://{host}/v1/text-to-speech/nPczCjzI2devNBz1zQrb?output_format=mp3_44100_128',data=json.dumps(body).encode(),headers=H)
  open(f'{P}/toma-en.mp3','wb').write(urllib.request.urlopen(r,timeout=180).read()); print('OK',host); break
else: sys.exit('NINGUNA CUENTA CON SALDO')
