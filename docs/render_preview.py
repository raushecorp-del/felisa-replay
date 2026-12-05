"""Generate the private review clip from a local report; requires Pillow and FFmpeg."""
import json, pathlib, shutil, subprocess
from PIL import Image,ImageDraw,ImageFont
root=pathlib.Path(__file__).resolve().parents[1]
out=root/'build'
report=json.loads((out/'report.json').read_text(encoding='utf-8'))
p=max(report['pools'],key=lambda x:len(x['stress']['vetoes']))
if report['provider']=='geckoterminal': provider='GeckoTerminal · development preview'
else: provider='CoinGecko API · Solana'
W,H=1280,720
bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
regular='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def f(n,heavy=False): return ImageFont.truetype(bold if heavy else regular,n)
def tx(d, pos, s, n, fill='#eff7f3', b=False):d.text(pos,s,font=f(n,b),fill=fill)
def panel(d,rect):d.rounded_rectangle(rect,22,fill='#102720',outline='#326051',width=2)
def usd(x):return f'${x:,.2f}' if x>=0 else f'-${abs(x):,.2f}'
def page(k,title,sub):
 im=Image.new('RGB',(W,H),'#0a1a15');d=ImageDraw.Draw(im)
 tx(d,(80,52),'FELISA   /   SOLANA RISK LAB',23,'#8dffc7',True)
 tx(d,(80,118),title,56,b=True);tx(d,(80,201),sub,24,'#c7ddd4')
 tx(d,(80,662),provider,18,'#8dffc7');tx(d,(1030,662),f'{k} / 3  ·  SIMULATION',17,'#b3c8bf')
 return im,d
slides=[]
im,d=page(1,'Would you take the same trade?','Replay real Solana pool history with two versions of the same rule.')
for i,(k,v,z) in enumerate([('01    SIGNAL','Historical breakout','Signal at close; hypothetical fill at next open.'),('02    COST','Fees + slippage','The same estimated costs apply to both sides.'),('03    GUARD','Explain each veto','Volume-based participation cap, visible in the log.')]):
 y=278+i*111;panel(d,(80,y,1200,y+91));tx(d,(104,y+12),k,16,'#8dffc7',True);tx(d,(104,y+37),v,27,b=True);tx(d,(475,y+35),z,21,'#c7ddd4')
slides.append((im,'FELISA Replay asks a simple question. What changes if we audit the same entry rule before a simulated fill? We replay real Solana pool history, apply the same costs, and explain each veto. No wallet or live orders.'))
im,d=page(2,'Put the cost next to the result',p['label']+' · illustrative historical simulation, not a trading recommendation.')
for i,(lab,num) in enumerate([('Baseline gross',p['exposed']['gross']),('Estimated cost',p['exposed']['costs']),('Baseline net',p['exposed']['net'])]):
 x=80+i*380;panel(d,(x,293,x+360,478));tx(d,(x+21,321),lab,22,'#c7ddd4');tx(d,(x+21,375),usd(num),41,b=True)
tx(d,(80,541),'Estimated fees and slippage are not historical execution quotes.',25,'#c7ddd4')
slides.append((im,'We show the gross result, estimated costs, and net result side by side. These are hypothetical fills on hourly candles. Volume is a proxy, not verified market depth, and the result does not predict profitability.'))
im,d=page(3,'Make the veto explain itself','The stress preset caps participation at 0.1% of recent hourly volume.')
for i,e in enumerate(p['stress']['vetoes'][:3]):
 y=283+i*85;panel(d,(80,y,1200,y+72))
 tx(d,(106,y+20),e['reason'].replace('_',' '),26,'#ffd785',True)
 tx(d,(440,y+21),usd(e['average_hourly_volume'])+' avg hourly volume',24,'#c7ddd4')
if not p['stress']['vetoes']:tx(d,(80,295),'No veto in this sample.',28)
tx(d,(80,560),f"{len(p['stress']['vetoes'])} vetoes · {len(p['stress']['trades'])} hypothetical fills for this preset",25,'#c7ddd4')
slides.append((im,'Switch to the strict stress preset. Every veto has a reason and the recent volume used for the decision. This preset is a stress test, not a trading recommendation. Historical simulation only.'))
paths=[]
for i,(im,words) in enumerate(slides,1):
 frame=out/f'preview-{i}.png'; im.save(frame)
 speech=out/f'speech-{i}.txt'; speech.write_text(words,encoding='utf-8')
 clip=out/f'part-{i}.mp4'
 cmd=['ffmpeg','-y','-loglevel','error','-loop','1','-framerate','24','-i',str(frame),'-f','lavfi','-i',f'flite=textfile={speech}:voice=slt','-c:v','libx264','-preset','veryfast','-crf','22','-pix_fmt','yuv420p','-c:a','aac','-af','apad=pad_dur=1','-shortest',str(clip)]
 subprocess.run(cmd,check=True)
 paths.append(clip)
listing=out/'concat.txt';listing.write_text(''.join(f"file '{p.name}'\n" for p in paths))
subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(out/'FELISA-Replay-preview.mp4')],check=True)
