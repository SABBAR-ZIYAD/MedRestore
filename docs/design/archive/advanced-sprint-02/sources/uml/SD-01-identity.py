from pathlib import Path
import html, cairosvg
p=Path('/mnt/data/MedRestore-Sprint-02'); name='SD-01-identity'; xs=[100,350,600,850,1100]; actors=['Visitor','Frontend','API Gateway','Identity Service','identity_db']; a=[]
def add(s): a.append(s)
def txt(x,y,t,size=14,anchor='middle'): add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="#172b42">{html.escape(t)}</text>')
def msg(y,i,j,t,ret=False):
 x,z=xs[i],xs[j]; dash="stroke-dasharray='"+"6 4"+"'" if ret else ""; add(f'<path d="M{x} {y} H{z}" stroke="#334155" stroke-width="1.5" {dash} marker-end="url(#arrow)"/>');txt((x+z)/2,y-7,t,12)
def frame(y,h,label):
 add(f'<rect x="20" y="{y}" width="1160" height="{h}" fill="none" stroke="#64748b"/>');txt(30,y+17,label,13,'start')
def sep(y,label):
 add(f'<path d="M20 {y} H1180" stroke="#64748b" stroke-dasharray="5 4"/>');txt(30,y+17,label,12,'start')
add('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1110" viewBox="0 0 1200 1110" font-family="DejaVu Sans, sans-serif"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L7 4 L0 8" fill="none" stroke="#334155"/></marker></defs><rect width="1200" height="1110" fill="white"/>');txt(600,28,'SD-01 — Registration and authentication',22)
for x,t in zip(xs,actors):
 add(f'<rect x="{x-87}" y="45" width="174" height="36" rx="4" fill="#e8eff8" stroke="#64748b"/><path d="M{x} 81 V1090" stroke="#94a3b8" stroke-dasharray="5 5"/>');txt(x,68,t)
frame(100,430,'opt [visitor chooses registration]');msg(145,0,1,'Submit registration');msg(180,1,2,'POST /api/auth/register');msg(215,2,3,'POST /auth/register');frame(230,255,'alt [valid data and unique email]');msg(275,3,4,'TX: insert ACTIVE user + USER role');msg(310,4,3,'Commit',True);msg(345,3,2,'201 Created',True);msg(375,2,1,'201 Created',True);sep(390,'else [invalid / duplicate / persistence failure]');msg(435,3,2,'400 / 409 / 503',True);msg(465,2,1,'Error; no account created',True);msg(510,1,0,'Display outcome',True)
frame(550,535,'opt [visitor chooses independent login]');msg(590,0,1,'Submit credentials');msg(625,1,2,'POST /api/auth/login');msg(660,2,3,'POST /auth/login');msg(695,3,4,'Read account and roles');msg(730,4,3,'Account snapshot',True);frame(745,295,'alt [valid credentials and ACTIVE account]');msg(790,3,4,'TX: recheck ACTIVE; insert session + token hash');msg(825,4,3,'Commit',True);msg(860,3,2,'200 + JWT + refresh cookie',True);msg(895,2,1,'200 + JWT + refresh cookie',True);sep(910,'else [invalid credentials / inactive / persistence failure]');msg(955,3,2,'401 / 503; no session issued',True);msg(990,2,1,'Error',True);msg(1065,1,0,'Display outcome',True);add('</svg>')
s=''.join(a); d=p/'diagrams/sequences'; (d/(name+'.svg')).write_text(s); cairosvg.svg2png(bytestring=s.encode(),write_to=str(d/(name+'.png')))
