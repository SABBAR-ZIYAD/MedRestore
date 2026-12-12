from pathlib import Path
import html,cairosvg
p=Path(__file__).resolve().parents[2]; d=p/'diagrams/sequences'; d.mkdir(parents=True,exist_ok=True)
W,H=1800,1600; xs=[150,450,750,1050,1350,1650]; a=[]
def add(s): a.append(s)
def txt(x,y,t,size=15,anchor='middle'): add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="#172b42">{html.escape(t)}</text>')
def msg(y,i,j,t,kind='sync'):
 dash='stroke-dasharray="6 4"' if kind=='return' else ''; marker='open' if kind!='sync' else 'solid'; add(f'<path d="M{xs[i]} {y} H{xs[j]}" stroke="#334155" stroke-width="1.6" {dash} marker-end="url(#{marker})"/>');txt((xs[i]+xs[j])/2,y-9,t,14)
def frame(y,h,t): add(f'<rect x="20" y="{y}" width="1760" height="{h}" fill="none" stroke="#64748b"/>');txt(32,y+22,t,15,'start')
def sep(y,t): add(f'<path d="M20 {y} H1780" stroke="#64748b" stroke-dasharray="5 4"/>');txt(32,y+22,t,15,'start')
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="DejaVu Sans,sans-serif"><defs><marker id="open" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L7 4 L0 8" fill="none" stroke="#334155"/></marker><marker id="solid" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L7 4 L0 8Z" fill="#334155"/></marker></defs><rect width="100%" height="100%" fill="white"/>');txt(900,32,'SD-10 — Manual deletion and active reservations',25)
for x,t in zip(xs,['Gateway / UI','Asset Service','asset_db','Object Storage','RabbitMQ','Restoration']):
 add(f'<rect x="{x-125}" y="50" width="250" height="40" rx="4" fill="#e8eff8" stroke="#64748b"/><path d="M{x} 90 V1575" stroke="#94a3b8" stroke-dasharray="5 5"/>');txt(x,75,t,16)
msg(130,0,1,'DELETE /assets/{id} (authorized; ref SD-02)');msg(175,1,2,'TX: lock original; check owner and reservations');msg(220,2,1,'Eligibility decision','return')
frame(245,160,'alt [original has active reservation]');msg(300,1,0,'409 Conflict; no deletion','return');sep(325,'else [eligible original or authorized official result]');msg(380,1,2,'Mark target(s) DELETING; commit')
msg(450,1,0,'202 Accepted; content access blocked','return');frame(480,365,'loop [cleanup until each target is removed]');msg(530,1,3,'Delete object by immutable key');msg(575,3,1,'Deleted / absent / failure','return');frame(600,220,'alt [confirmed absent]');msg(650,1,2,'TX: DELETED + AssetDeleted outbox');msg(695,2,1,'Commit','return');sep(720,'else [failure or uncertain deletion]');msg(775,1,2,'Keep DELETING; retry after 5 min')
msg(890,1,4,'Publish AssetDeleted via outbox','async');msg(935,4,5,'Deliver lifecycle event','async');msg(980,5,4,'ACK after availability update commits','async')
frame(1020,220,'ref [concurrent reservation acquisition]');msg(1070,5,1,'Reserve original for new job');msg(1115,1,2,'Lock same original row; check AVAILABLE');msg(1160,2,1,'Grant or reject atomically','return');msg(1205,1,5,'Reservation decision','return')
frame(1260,260,'ref [abandoned reservation reconciliation — proposed]');msg(1310,1,5,'Resolve aged reservation (jobId)');msg(1355,5,1,'Committed job / durable abort / unknown','return');msg(1400,1,2,'Release only on durable abort or terminal job');msg(1445,2,1,'Commit idempotently','return');txt(900,1495,'Unknown outcome: retain reservation. Never release solely because a job lookup returns 404.',15)
txt(900,1550,'Job status and history remain unchanged. Result-only deletion preserves the original.',15);add('</svg>');s=''.join(a);name='SD-10-deletion';(d/(name+'.svg')).write_text(s);cairosvg.svg2png(bytestring=s.encode(),write_to=str(d/(name+'.png')))
