# Genera la biblioteca de efectos con ElevenLabs Sound Effects. La clave la pone el proxy.
import json,urllib.request,os,sys
H={'xi-api-key':'relleno','Content-Type':'application/json'}
FX={
 "whoosh_fast":("Fast clean cinematic whoosh transition, airy swish passing quickly, no music, no reverb tail",1.0),
 "whoosh_deep":("Deep cinematic whoosh with low rumble, heavy object swooshing past the camera, documentary trailer style, no music",1.3),
 "swish_soft":("Soft subtle swish transition, light air movement, gentle and clean, no music",0.8),
 "impact_hit":("Cinematic trailer impact hit, deep boom with sub bass punch and short dark tail, no music",2.0),
 "sub_drop":("Cinematic sub bass drop, deep low boom falling in pitch, documentary reveal, no music",2.0),
 "riser":("Short cinematic tension riser, rising whoosh building suspense and ending abruptly, no music",2.0),
 "ui_pop":("Soft clean modern UI pop, map pin drop click, subtle and short",0.5),
 "tick_roll":("Fast mechanical counter rolling, odometer digits ticking quickly then stopping, clean close mic",1.2),
 "clock_tick":("Old clock ticking loudly, four steady ticks, close mic, dry",2.2),
 "paper_turn":("Quick old map paper unfolding rustle, crisp parchment, close mic",1.0),
}
s=json.load(urllib.request.urlopen(urllib.request.Request('https://api.us.elevenlabs.io/v1/user/subscription',headers=H)))
print('quedan',s['character_limit']-s['character_count'])
os.makedirs('sfx/biblioteca',exist_ok=True)
for k,(txt,d) in FX.items():
  for v in (1,2):
    out=f'sfx/biblioteca/{k}_{v}.mp3'
    if os.path.exists(out): continue
    body={'text':txt,'duration_seconds':d,'prompt_influence':0.6}
    r=urllib.request.Request('https://api.us.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128',data=json.dumps(body).encode(),headers=H)
    try: open(out,'wb').write(urllib.request.urlopen(r,timeout=120).read()); print('ok',out)
    except urllib.error.HTTPError as e: print('ERROR',k,e.code,e.read()[:300]); sys.exit(1)
s=json.load(urllib.request.urlopen(urllib.request.Request('https://api.us.elevenlabs.io/v1/user/subscription',headers=H)))
print('quedan',s['character_limit']-s['character_count'])
