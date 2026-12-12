from pathlib import Path
import html,cairosvg
p=Path(__file__).resolve().parents[2]; d=p/'diagrams/sequences'; d.mkdir(parents=True,exist_ok=True); name='SD-05-inference'
actors=['RabbitMQ','Inference','ModelRegistry','Asset','Object Storage','asset_db','Restoration','restoration_db']; xs=[125+i*250 for i in range(len(actors))]; W=2000; H=1850; a=[]
def add(s):a.append(s)
def txt(x,y,t,size=14,anchor='middle'):add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="#172b42">{html.escape(t)}</text>')
def msg(y,i,j,t,ret=False):
 x,z=xs[i],xs[j]; dash='stroke-dasharray="6 4"' if ret else '';add(f'<path d="M{x} {y} H{z}" stroke="#334155" stroke-width="1.6" {dash} marker-end="url(#arrow)"/>');txt((x+z)/2,y-8,t,13)
def frame(y,h,label):add(f'<rect x="20" y="{y}" width="{W-40}" height="{h}" fill="none" stroke="#64748b"/>');txt(30,y+20,label,15,'start')
def sep(y,label):add(f'<path d="M20 {y} H{W-20}" stroke="#64748b" stroke-dasharray="5 4"/>');txt(30,y+20,label,14,'start')
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="DejaVu Sans,sans-serif"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L7 4 L0 8" fill="none" stroke="#334155"/></marker></defs><rect width="{W}" height="{H}" fill="white"/>');txt(W/2,30,'SD-05 — Successful inference and result registration',24)
for x,t in zip(xs,actors):add(f'<rect x="{x-105}" y="50" width="210" height="40" rx="4" fill="#e8eff8" stroke="#64748b"/><path d="M{x} 90 V{H-20}" stroke="#94a3b8" stroke-dasharray="5 5"/>');txt(x,75,t,15)
msg(130,0,1,'RestorationRequested (manual ack)')
msg(175,1,0,'Publish InferenceStarted');msg(220,0,1,'Confirm',True)
msg(265,0,6,'InferenceStarted');msg(310,6,7,'TX: validate current attempt; record start / lease');msg(355,7,6,'Commit',True);msg(400,6,0,'Ack start event')
msg(445,1,3,'GET internal source content; scoped credential');msg(490,3,5,'Validate source and reservation');msg(535,5,3,'Metadata',True);msg(580,3,4,'Read original object');msg(625,4,3,'Binary',True);msg(670,3,1,'Original binary',True)
msg(715,1,2,'Resolve pinned checkpoint');msg(760,2,1,'Loaded model',True)
txt(xs[1],805,'Decode / grayscale / resize / normalize',12);txt(xs[1],830,'Execute model; measure duration',12);txt(xs[1],855,'Validate output; encode PNG',12)
msg(900,1,3,'POST internal result (jobId, attemptNumber, PNG)')
frame(920,300,'alt [new result registration]');msg(965,3,4,'Store derived object');msg(1010,3,5,'TX: insert result metadata; unique job + attempt');msg(1055,5,3,'Commit',True);sep(1080,'else [same attempt already registered]');msg(1125,3,5,'Retrieve existing result');msg(1170,5,3,'Existing result ID',True)
msg(1250,3,1,'resultAssetId',True);msg(1295,1,0,'Publish InferenceSucceeded');msg(1340,0,1,'Confirm and routing verified',True);msg(1385,1,0,'Ack original command')
msg(1430,0,6,'InferenceSucceeded');msg(1475,6,7,'TX: fence current attempt; complete job + attempt + outbox');msg(1520,7,6,'Commit',True);msg(1565,6,0,'Ack outcome');msg(1610,6,0,'Outbox: RestorationCompleted');msg(1655,0,6,'Confirm and routing verified',True);msg(1700,0,3,'RestorationCompleted');msg(1745,3,5,'TX: release reservation; update retention');msg(1790,3,0,'Ack after commit');txt(W/2,1830,'Success path only. Event deliveries can overlap; duplicates, failures and fencing protocol detailed in SD-06/08/14.',14);add('</svg>');s=''.join(a);(d/(name+'.svg')).write_text(s);cairosvg.svg2png(bytestring=s.encode(),write_to=str(d/(name+'.png')))
