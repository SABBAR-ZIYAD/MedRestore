#!/usr/bin/env python3
"""Render a restricted subset of the included PlantUML sequences to preview SVG/PNG.
NOT a PlantUML engine or syntax/conformance validator. The canonical input is .puml.
Native exports should be generated with PlantUML when available; see README.
"""
import re, sys, json, html, textwrap
from pathlib import Path
from PIL import ImageFont, Image
import cairosvg
from xml.etree import ElementTree as ET
HERE=Path(__file__).resolve().parent
OUT=HERE.parent.parent/'diagrams/sequences'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
font=ImageFont.truetype(FONT,14); bold=ImageFont.truetype(BOLD,14)
def esc(s): return html.escape(s,quote=True)
def wrap(s,n): return textwrap.wrap(s,width=n,break_long_words=True,break_on_hyphens=False) or ['']
def render(p):
    lines=p.read_text().splitlines(); assert lines[0]=='@startuml' and lines[-1]=='@enduml'
    parts=[]; rows=[]; title=''; stack=[]; act={}; fragments=[]; activations=[]; edges=[]; y=105; maxdepth=0
    for i,line in enumerate(lines[1:-1],2):
        t=line.strip()
        if not t or t.startswith("'") or t.startswith(('skinparam ','hide ')): continue
        if t.startswith('title '): title=t[6:]; continue
        m=re.fullmatch(r'(actor|participant|database|queue) "([^"]+)" as (\w+)',t)
        if m:
            k,l,a=m.groups(); assert a not in [x[0] for x in parts]; parts.append((a,l,k)); continue
        aindex={a:j for j,(a,_,_) in enumerate(parts)}
        m=re.fullmatch(r'(\w+)\s*(-->|->>|->)\s*(\w+)\s*:\s*(.*)',t)
        if m:
            a,op,b,msg=m.groups(); assert a in aindex and b in aindex,(p,i,t)
            span=abs(aindex[a]-aindex[b]); n=23 if not span else min(95, max(25,span*25)); ls=wrap(msg,n)
            h=23+len(ls)*19+(18 if not span else 0)
            rows.append(('msg',y,(a,op,b,ls))); edges.append((a,b,op,msg)); y+=h; continue
        m=re.fullmatch(r'(activate|deactivate) (\w+)',t)
        if m:
            op,a=m.groups(); assert a in aindex
            if op=='activate': act.setdefault(a,[]).append(y-9)
            else:
                assert act.get(a),(p,i,'unbalanced deactivate'); activations.append((a,act[a].pop(),y-7))
            continue
        m=re.fullmatch(r'(alt|opt|loop|group)\s+(.+)',t)
        if m:
            op,label=m.groups(); depth=len(stack); maxdepth=max(maxdepth,depth+1)
            f={'op':op,'label':label,'y':y,'depth':depth,'branches':[]}; stack.append(f); y+=37; continue
        if t.startswith('else '):
            assert stack and stack[-1]['op']=='alt',(p,i,t)
            stack[-1]['branches'].append((y,t[5:])); y+=34; continue
        if t=='end':
            assert stack,(p,i,t); f=stack.pop(); f['end']=y+7; fragments.append(f); y+=17; continue
        m=re.fullmatch(r'note over (\w+),(\w+)\s*:\s*(.*)',t)
        if m:
            a,b,msg=m.groups(); assert a in aindex and b in aindex
            ls=wrap(msg,45); rows.append(('note',y,(a,b,ls))); y+=len(ls)*19+28; continue
        raise AssertionError((p,i,'unsupported line',t))
    assert not stack and all(not v for v in act.values()),(p,'unbalanced fragments/activations')
    assert len(parts)>1 and edges and activations and fragments
    W=max(920, len(parts)*240+140); H=y+42
    spacing=(W-240)/(len(parts)-1); xs={a:120+j*spacing for j,(a,_,_) in enumerate(parts)}
    v=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(W)}" height="{int(H)}" viewBox="0 0 {W} {H}">','<rect width="100%" height="100%" fill="#fff"/>', '<defs><marker id="sync" markerWidth="9" markerHeight="8" refX="8" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#26354a"/></marker><marker id="open" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto"><path d="M0 0L8 4.5L0 9" fill="none" stroke="#26354a" stroke-width="1.2"/></marker></defs>']
    def text(x,y,s,size=14,anchor='middle',weight='normal',color='#26354a'):
        v.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{color}">{esc(s)}</text>')
    def line(x1,y1,x2,y2,stroke='#64748b',dash='',marker=''):
        v.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="1.3" {("stroke-dasharray=\""+dash+"\"") if dash else ""} {("marker-end=\"url(#"+marker+")\"") if marker else ""}/>')
    text(W/2,28,title,20,weight='bold');text(W/2,48,'Local preview from canonical PlantUML source — native rendering pending',11,color='#64748b')
    for a,l,k in parts:
        x=xs[a]; v.append(f'<rect x="{x-95}" y="62" width="190" height="32" rx="5" fill="#edf3fa" stroke="#527198"/>');text(x,83,l,13,weight='bold');line(x,94,x,H-22,dash='5 5')
    for f in sorted(fragments,key=lambda f:(f['depth'],f['y'])):
        d=f['depth']; x=14+d*13; w=W-2*x; sy=f['y']; ey=f['end']; color='#52677c' if f['op']!='group' else '#0e766e';
        v.append(f'<rect x="{x}" y="{sy}" width="{w}" height="{ey-sy}" fill="none" stroke="{color}" stroke-width="1.4"/>')
        label=f"{f['op']} [{f['label']}]"; tw=min(w-8,bold.getlength(label)+16);v.append(f'<rect x="{x}" y="{sy}" width="{tw}" height="24" fill="#edf3fa" stroke="{color}"/>');text(x+7,sy+17,label,13,'start','bold',color)
        for by,bl in f['branches']:
            line(x,by,x+w,by,color,'6 4'); tw=min(w-8,font.getlength(bl)+18);v.append(f'<rect x="{x+4}" y="{by+2}" width="{tw}" height="22" fill="#fff"/>');text(x+10,by+18,'['+bl+']',13,'start',color=color)
    for a,sy,ey in activations:
        x=xs[a];v.append(f'<rect x="{x-5}" y="{sy}" width="10" height="{max(3,ey-sy)}" fill="#cbdcf0" stroke="#527198" stroke-width="1"/>')
    for kind,yy,data in rows:
        if kind=='note':
            a,b,ls=data;x=(xs[a]+xs[b])/2;tw=max(font.getlength(t) for t in ls)+20; ht=len(ls)*19+12;v.append(f'<rect x="{x-tw/2}" y="{yy}" width="{tw}" height="{ht}" rx="3" fill="#fff5d6" stroke="#a77916"/>');
            for j,t in enumerate(ls): text(x,yy+18+j*19,t)
            continue
        a,op,b,ls=data; x1=xs[a];x2=xs[b]; Y=yy+len(ls)*19+5; x=(x1+x2)/2 if a!=b else x1+(105 if x1<W-230 else -105)
        for j,t in enumerate(ls):
            tw=font.getlength(t)+8;v.append(f'<rect x="{x-tw/2}" y="{yy+j*19}" width="{tw}" height="19" fill="white"/>');text(x,yy+j*19+14,t)
        if a==b:
            side=1 if x1<W-230 else -1; v.append(f'<path d="M{x1},{Y} h{side*42} v17 h{-side*42}" fill="none" stroke="#26354a" stroke-width="1.3" marker-end="url(#sync)"/>')
        else: line(x1,Y,x2,Y,'#26354a','6 4' if op=='-->' else '', 'sync' if op=='->' else 'open')
    v.append('</svg>'); svg='\n'.join(v).encode(); OUT.mkdir(exist_ok=True,parents=True); dest=OUT/(p.stem+'.svg');dest.write_bytes(svg);ET.fromstring(svg); png=OUT/(p.stem+'.png');cairosvg.svg2png(bytestring=svg,write_to=str(png));
    with Image.open(png) as im: im.verify()
    return {'id':p.stem,'participants':len(parts),'messages':len(edges),'activations':len(activations),'fragments':len(fragments),'async_messages':sum(e[2]=='->>' for e in edges),'dashed_returns':sum(e[2]=='-->' for e in edges),'width':int(W),'height':int(H)}
if __name__=='__main__':
    files=sorted(HERE.glob('SD-*.puml')); assert len(files)==12
    report=[render(p) for p in files]; print(json.dumps(report,indent=2))
