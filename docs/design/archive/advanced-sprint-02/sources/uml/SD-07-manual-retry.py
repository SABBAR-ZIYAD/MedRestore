from pathlib import Path
import html,cairosvg
p=Path(__file__).resolve().parents[2]; d=p/'diagrams/sequences'; d.mkdir(parents=True,exist_ok=True); name='SD-07-manual-retry'
actors=['Frontend','Gateway','Identity','Restoration','restoration_db','Asset','asset_db','Outbox Publisher','RabbitMQ']; xs=[125+i*250 for i in range(len(actors))]; W=2250; H=1480; a=[]
def add(s):a.append(s)
def txt(x,y,t,size=14,anchor='middle'):add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="#172b42">{html.escape(t)}</text>')
def msg(y,i,j,t,ret=False):
 x,z=xs[i],xs[j]; dash='stroke-dasharray="6 4"' if ret else '';add(f'<path d="M{x} {y} H{z}" stroke="#334155" stroke-width="1.6" {dash} marker-end="url(#arrow)"/>');txt((x+z)/2,y-8,t,13)
def frame(y,h,label):
 inset=60 if y==825 else 40 if y==715 else 20
 add(f'<rect x="{inset}" y="{y}" width="{W-2*inset}" height="{h}" fill="none" stroke="#64748b"/>');txt(inset+10,y+20,label,15,'start')
def sep(y,label):add(f'<path d="M20 {y} H{W-20}" stroke="#64748b" stroke-dasharray="5 4"/>');txt(30,y+20,label,14,'start')
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="DejaVu Sans,sans-serif"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L7 4 L0 8" fill="none" stroke="#334155"/></marker></defs><rect width="{W}" height="{H}" fill="white"/>');txt(W/2,30,'SD-07 — Manual retry',24)
for x,t in zip(xs,actors):add(f'<rect x="{x-105}" y="50" width="210" height="40" rx="4" fill="#e8eff8" stroke="#64748b"/><path d="M{x} 90 V{H-20}" stroke="#94a3b8" stroke-dasharray="5 5"/>');txt(x,75,t,15)
msg(130,0,1,'POST /restorations/{failedJobId}/retry');msg(175,1,2,'Verify active session');msg(220,2,1,'Active; ROLE_USER',True);msg(265,1,3,'Forward authenticated request');msg(310,3,4,'Read owned failed job and pinned model');msg(355,4,3,'Job, failure classification, model availability',True)
frame(380,860,'alt [not owned / not FAILED / ineligible / model unavailable]');msg(430,3,1,'404 / 409');msg(475,1,0,'Reject; no new job',True)
sep(515,'else [eligible; allocate new job UUID]');msg(560,3,5,'Reserve original (new jobId, ownerId)');msg(605,5,6,'TX: lock source; validate and reserve');msg(650,6,5,'Commit or reject',True);msg(695,5,3,'Reservation outcome',True);frame(715,520,'alt [reservation confirmed]');msg(760,3,4,'TX: insert new job, attempt 1, outbox; preserve parent');msg(805,4,3,'Commit or failure',True);frame(825,290,'alt [commit confirmed]');msg(870,3,1,'202 Accepted (new jobId)',True);msg(915,1,0,'202 Accepted',True);sep(960,'else [rollback confirmed / outcome uncertain]');msg(1005,3,5,'Release only after confirmed rollback; otherwise reconcile');msg(1050,3,1,'503 if acceptance cannot be confirmed',True);msg(1095,1,0,'503',True)
sep(1150,'else [reservation rejected]');msg(1195,3,1,'404 / 409 / 503; no new job',True);msg(1225,1,0,'Reject',True)
frame(1250,185,'opt [new job committed; independent dispatch]');msg(1290,7,4,'Read eligible outbox');msg(1330,7,8,'Publish RestorationRequested');msg(1370,8,7,'Confirm and routing verified',True);msg(1410,7,4,'Mark published');txt(W/2,1460,'Parent job remains FAILED. Unknown commit and broker failure follow SD-04.',14);add('</svg>');s=''.join(a);(d/(name+'.svg')).write_text(s);cairosvg.svg2png(bytestring=s.encode(),write_to=str(d/(name+'.png')))
