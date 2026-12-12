from pathlib import Path
import html,cairosvg
p=Path(__file__).resolve().parents[2]; d=p/'diagrams/sequences'; d.mkdir(parents=True,exist_ok=True)
W,H=1800,1350; xs=[150,450,750,1050,1350,1650]; a=[]
def add(s): a.append(s)
def txt(x,y,t,size=15,anchor='middle'): add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="#172b42">{html.escape(t)}</text>')
def msg(y,i,j,t,kind='sync'):
 dash='stroke-dasharray="6 4"' if kind=='return' else ''; marker='open' if kind!='sync' else 'solid'; add(f'<path d="M{xs[i]} {y} H{xs[j]}" stroke="#334155" stroke-width="1.6" {dash} marker-end="url(#{marker})"/>');txt((xs[i]+xs[j])/2,y-9,t,14)
def frame(y,h,t): add(f'<rect x="20" y="{y}" width="1760" height="{h}" fill="none" stroke="#64748b"/>');txt(32,y+22,t,15,'start')
def sep(y,t): add(f'<path d="M20 {y} H1780" stroke="#64748b" stroke-dasharray="5 4"/>');txt(32,y+22,t,15,'start')
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="DejaVu Sans,sans-serif"><defs><marker id="open" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L7 4 L0 8" fill="none" stroke="#334155"/></marker><marker id="solid" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L7 4 L0 8Z" fill="#334155"/></marker></defs><rect width="100%" height="100%" fill="white"/>');txt(900,32,'SD-08 — Duplicate commands and stale outcomes',25)
for x,t in zip(xs,['RabbitMQ','Inference worker','Restoration','restoration_db','Asset Service','asset_db']):
 add(f'<rect x="{x-125}" y="50" width="250" height="40" rx="4" fill="#e8eff8" stroke="#64748b"/><path d="M{x} 90 V1325" stroke="#94a3b8" stroke-dasharray="5 5"/>');txt(x,75,t,16)
msg(130,0,1,'Deliver command (job, attempt)','async');msg(175,1,2,'Claim attempt (execution UUID)');msg(220,2,3,'TX: lock job + attempt; claim once');msg(265,3,2,'Claim decision','return');msg(310,2,1,'Granted / busy / obsolete','return')
frame(335,310,'alt [claim granted]');msg(380,1,4,'Register provisional result (job, attempt, execution UUID)');msg(425,4,5,'TX: unique result; private object key');msg(470,5,4,'Committed result ID','return');msg(515,4,1,'Result ID','return');msg(560,1,0,'Publish success with execution UUID','async');msg(605,0,1,'Publisher confirm; then ACK command','return')
frame(665,190,'alt [duplicate command: busy or obsolete]');msg(710,1,0,'ACK duplicate; recovery owns expired claims','async');sep(735,'else [claim response unknown / dependency unavailable]');msg(790,1,0,'Defer / requeue with backoff; do not execute','async')
frame(875,300,'alt [outcome matches current claim and unexpired lease]');msg(920,0,2,'Deliver outcome','async');msg(965,2,3,'TX: lock; validate fence; apply once + outbox');msg(1010,3,2,'Commit','return');msg(1055,2,0,'ACK outcome','async');sep(1080,'else [duplicate / stale / expired / terminal]');msg(1135,2,0,'ACK after durable state check; no transition','async')
msg(1210,4,2,'Authorize result access: official job/result pair?');msg(1255,2,4,'Allow only matching COMPLETED job; otherwise deny','return');txt(900,1310,'Provisional artifacts remain private; reconcile losing attempts. Claim API and execution UUID are proposed refinements.',15);add('</svg>');s=''.join(a);name='SD-08-fencing';(d/(name+'.svg')).write_text(s);cairosvg.svg2png(bytestring=s.encode(),write_to=str(d/(name+'.png')))
