from pathlib import Path
import html,cairosvg
p=Path(__file__).resolve().parents[2]; d=p/'diagrams/sequences'; d.mkdir(parents=True,exist_ok=True); name='SD-06-retry'
actors=['Inference','RabbitMQ','Recovery Scheduler','Restoration','restoration_db','Outbox Publisher','Asset','asset_db']; xs=[125+i*250 for i in range(len(actors))]; W=2000; H=1660; a=[]
def add(s):a.append(s)
def txt(x,y,t,size=14,anchor='middle'):add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="#172b42">{html.escape(t)}</text>')
def msg(y,i,j,t,ret=False):
 x,z=xs[i],xs[j]; dash='stroke-dasharray="6 4"' if ret else '';add(f'<path d="M{x} {y} H{z}" stroke="#334155" stroke-width="1.6" {dash} marker-end="url(#arrow)"/>');txt((x+z)/2,y-8,t,13)
def frame(y,h,label):add(f'<rect x="20" y="{y}" width="{W-40}" height="{h}" fill="none" stroke="#64748b"/>');txt(30,y+20,label,15,'start')
def sep(y,label):add(f'<path d="M20 {y} H{W-20}" stroke="#64748b" stroke-dasharray="5 4"/>');txt(30,y+20,label,14,'start')
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="DejaVu Sans,sans-serif"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L7 4 L0 8" fill="none" stroke="#334155"/></marker></defs><rect width="{W}" height="{H}" fill="white"/>');txt(W/2,30,'SD-06 — Automatic retry and terminal failure',24)
for x,t in zip(xs,actors):add(f'<rect x="{x-105}" y="50" width="210" height="40" rx="4" fill="#e8eff8" stroke="#64748b"/><path d="M{x} 90 V{H-20}" stroke="#94a3b8" stroke-dasharray="5 5"/>');txt(x,75,t,15)
frame(110,335,'alt [worker reports failure]')
msg(155,0,1,'Publish InferenceFailed (job, attempt, error, retryable)');msg(200,1,0,'Confirmed and routed',True);msg(245,0,1,'Ack command');msg(290,1,3,'Deliver InferenceFailed');sep(315,'else [processing lease expires]');msg(360,2,3,'Recover expired lease (every 10s)');msg(405,3,4,'Find expired PROCESSING attempt')
msg(480,3,4,'TX: lock job and attempt; recheck current state and lease')
frame(505,590,'alt [current attempt; retryable failure; attempt < 3]');msg(550,3,4,'Mark attempt FAILED; allocate next PENDING attempt');msg(595,3,4,'Job PENDING; insert delayed RestorationRequested outbox');msg(640,4,3,'Commit',True);msg(685,3,1,'Ack failure event if event-triggered');msg(730,5,4,'Read eligible outbox (5s / 15s delay)');msg(775,5,1,'Publish next attempt');msg(820,1,5,'Confirm and routing verified',True);msg(865,5,4,'Set publishedAt');sep(895,'else [current attempt; permanent failure or exhausted budget]');msg(940,3,4,'Mark attempt and job FAILED; insert RestorationFailed outbox');msg(985,4,3,'Commit',True);msg(1030,3,1,'Ack failure event if event-triggered');sep(1050,'else [duplicate, stale or no longer expired]');txt(W/2,1080,'No state change; acknowledge event after safe decision',13)
frame(1120,450,'opt [terminal failure committed]');msg(1165,5,4,'Read terminal outbox');msg(1210,5,1,'Publish RestorationFailed');msg(1255,1,5,'Confirm and routing verified',True);msg(1300,5,4,'Set publishedAt');msg(1345,1,6,'Deliver RestorationFailed');msg(1390,6,7,'TX: release reservation; update retention');msg(1435,7,6,'Commit',True);msg(1480,6,1,'Ack terminal event');txt(W/2,1540,'No official result exposed; stale artifacts reconciled separately.',14)
txt(W/2,1620,'Dispatch failures leave outbox unpublished. Lease/claim fencing detailed in SD-08 and SD-14.',14);add('</svg>');s=''.join(a);(d/(name+'.svg')).write_text(s);cairosvg.svg2png(bytestring=s.encode(),write_to=str(d/(name+'.png')))
