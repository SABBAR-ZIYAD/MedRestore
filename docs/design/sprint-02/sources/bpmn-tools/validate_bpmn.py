"""Local structural and DI checks for the seven non-executable BPMN collaboration models.
Not an OMG XSD validator and not a substitute for importing with bpmn.io.
Usage: python validate_bpmn.py [sprint-02 directory]
"""
import sys,json,math
from pathlib import Path
from collections import defaultdict,Counter
from lxml import etree as E
from PIL import Image
N={'b':'http://www.omg.org/spec/BPMN/20100524/MODEL','d':'http://www.omg.org/spec/BPMN/20100524/DI','dc':'http://www.omg.org/spec/DD/20100524/DC','di':'http://www.omg.org/spec/DD/20100524/DI'}
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
def local(x):return E.QName(x).localname
def rect(x):return tuple(float(x.get(k)) for k in ['x','y','width','height'])
def overlaps(a,b):return a[0]<b[0]+b[2] and a[0]+a[2]>b[0] and a[1]<b[1]+b[3] and a[1]+a[3]>b[1]
def enclosed(a,b):return a[0]>=b[0] and a[1]>=b[1] and a[0]+a[2]<=b[0]+b[2] and a[1]+a[3]<=b[1]+b[3]
def border(p,b):x,y=p;a,c,w,h=b;return (abs(x-a)<.01 or abs(x-a-w)<.01) and c-.01<=y<=c+h+.01 or (abs(y-c)<.01 or abs(y-c-h)<.01) and a-.01<=x<=a+w+.01
def walk(starts,graph):
 visited=set();stack=list(starts)
 while stack:
  x=stack.pop()
  if x not in visited:visited.add(x);stack.extend(graph[x])
 return visited
files=sorted((root/'sources/bpmn').glob('*.bpmn'));assert len(files)==7
reports=[];keys=set()
for f in files:
 tree=E.parse(str(f),E.XMLParser(resolve_entities=False,no_network=True));r=tree.getroot();assert r.tag=='{'+N['b']+'}definitions';ids=[x.get('id') for x in r.iter() if x.get('id')];assert len(ids)==len(set(ids));by={x.get('id'):x for x in r.iter() if x.get('id')}
 for x in r.iter():
  for a in ('sourceRef','targetRef','processRef','messageRef','bpmnElement'):
   if x.get(a):assert x.get(a) in by,(f.name,a,x.get(a))
  if local(x) in ('flowNodeRef','incoming','outgoing'):assert x.text in by
 procs=r.xpath('./b:process',namespaces=N);parts=r.xpath('./b:collaboration/b:participant',namespaces=N);assert len(r.xpath('./b:collaboration',namespaces=N))==1
 owner={x.get('id'):x.get('id') for x in parts};pmap={x.get('processRef'):x.get('id') for x in parts if x.get('processRef')};assert len(pmap)==len(procs)
 nodes={};seq={};lanes={};inc=defaultdict(list);out=defaultdict(list);forward=defaultdict(list);reverse=defaultdict(list)
 for p in procs:
  pid=p.get('id');assert p.get('isExecutable')=='false'
  ns={x.get('id'):x for x in p if local(x) in ('startEvent','endEvent','exclusiveGateway','serviceTask')};nodes.update(ns);owner.update({k:pmap[pid] for k in ns});ls=p.xpath('./b:laneSet/b:lane',namespaces=N);assert ls;refs=[x.text for l in ls for x in l.findall('b:flowNodeRef',N)];assert Counter(refs)==Counter(ns.keys());lanes.update({l.get('id'):(pmap[pid],{x.text for x in l.findall('b:flowNodeRef',N)}) for l in ls})
  fs={x.get('id'):x for x in p.findall('b:sequenceFlow',N)};seq.update(fs)
  for k,x in fs.items():
   a,b=x.get('sourceRef'),x.get('targetRef');assert a in ns and b in ns and a!=b;out[a].append(k);inc[b].append(k);forward[a].append(b);reverse[b].append(a)
  starts=[k for k,x in ns.items() if local(x)=='startEvent'];ends=[k for k,x in ns.items() if local(x)=='endEvent'];assert starts and ends;assert set(ns)==walk(starts,forward)==walk(ends,reverse),(f.name,pid,'reachability')
  for k,x in ns.items():
   assert Counter(inc[k])==Counter(y.text for y in x.findall('b:incoming',N));assert Counter(out[k])==Counter(y.text for y in x.findall('b:outgoing',N))
   assert bool(inc[k])==(k not in starts);assert bool(out[k])==(k not in ends)
   if local(x)=='exclusiveGateway' and len(out[k])>1:assert all(fs[y].get('name') and fs[y].find('b:conditionExpression',N) is not None for y in out[k]);assert len(set(fs[y].get('name') for y in out[k]))==len(out[k])
 msgs={x.get('id'):x for x in r.xpath('./b:collaboration/b:messageFlow',namespaces=N)};mi=defaultdict(list);mo=defaultdict(list)
 for k,x in msgs.items():
  a,b=x.get('sourceRef'),x.get('targetRef');assert a in owner and b in owner and owner[a]!=owner[b];assert x.get('name') and x.get('messageRef');mi[b].append(x);mo[a].append(x)
  for endpoint in (a,b):assert local(by[endpoint]) in ('participant','serviceTask','startEvent','endEvent')
  if x.get('name').startswith('RabbitMQ: '):keys.add(x.get('name')[10:])
 for k,x in nodes.items():
  md=x.find('b:messageEventDefinition',N);td=x.find('b:timerEventDefinition',N)
  if local(x)=='startEvent':
   assert (md is None)!=(td is None)
   if md is not None:assert len(mi[k])==1 and mi[k][0].get('messageRef')==md.get('messageRef')
   else:assert not mi[k] and td.find('b:timeCycle',N).text in ('R/PT1S','R/PT10S','R/PT5M')
  if local(x)=='endEvent' and mo[k]:assert md is not None and len(mo[k])==1 and mo[k][0].get('messageRef')==md.get('messageRef')
 plane=r.xpath('./d:BPMNDiagram/d:BPMNPlane',namespaces=N);assert len(plane)==1 and local(by[plane[0].get('bpmnElement')])=='collaboration'
 shape=plane[0].findall('d:BPMNShape',N);edge=plane[0].findall('d:BPMNEdge',N);boxes={x.get('bpmnElement'):rect(x.find('dc:Bounds',N)) for x in shape};edges={x.get('bpmnElement'):x for x in edge};assert len(boxes)==len(shape) and set(boxes)==set(nodes)|set(lanes)|{x.get('id') for x in parts};assert len(edges)==len(edge) and set(edges)==set(seq)|set(msgs)
 for x in boxes.values():assert all(math.isfinite(v) for v in x) and min(x[2:])>0
 for k,(p,ns) in lanes.items():assert enclosed(boxes[k],boxes[p]);assert all(enclosed(boxes[n],boxes[k]) for n in ns)
 for i,k in enumerate(nodes):
  assert all(not overlaps(boxes[k],boxes[n]) for n in list(nodes)[i+1:]),(f.name,k,'node overlap')
 for k,e in edges.items():
  x=(seq|msgs)[k];a,b=x.get('sourceRef'),x.get('targetRef');pts=[(float(w.get('x')),float(w.get('y'))) for w in e.findall('di:waypoint',N)];assert len(pts)>=2 and border(pts[0],boxes[a]) and border(pts[-1],boxes[b]),(f.name,k,'attachment')
  for (u,v),(uu,vv) in zip(pts,pts[1:]):
   assert (u==uu) != (v==vv),(f.name,k,'non-orthogonal or zero segment')
   if k in seq:assert all(enclosed((xx,yy,0,0),boxes[owner[a]]) for xx,yy in ((u,v),(uu,vv)))
   for n in nodes:
    if n in (a,b):continue
    q,z,w,h=boxes[n];assert not ((u==uu and q<u<q+w and max(min(v,vv),z)<min(max(v,vv),z+h)) or (v==vv and z<v<z+h and max(min(u,uu),q)<min(max(u,uu),q+w))),(f.name,k,n,'edge through node')
 labels=[rect(x) for x in plane[0].xpath('./d:BPMNShape/d:BPMNLabel/dc:Bounds|./d:BPMNEdge/d:BPMNLabel/dc:Bounds',namespaces=N)]
 for i,box in enumerate(labels):assert all(not overlaps(box,b) for n,b in boxes.items() if n in nodes);assert all(not overlaps(box,b) for b in labels[i+1:])
 svg=root/'diagrams/bpmn'/f.with_suffix('.svg').name;png=svg.with_suffix('.png');svgroot=E.parse(str(svg)).getroot();assert local(svgroot)=='svg';im=Image.open(png);im.verify();im=Image.open(png);assert im.size==(int(svgroot.get('width')),int(svgroot.get('height')))
 reports.append(dict(model=f.stem,participants=len(parts),lanes=len(lanes),nodes=len(nodes),sequence_flows=len(seq),message_flows=len(msgs),timer_starts=len(r.xpath('//b:timerEventDefinition',namespaces=N)),png_dimensions=list(im.size),status='PASS local structural/DI checks'))
expected={'restoration.requested','inference.started','inference.succeeded','inference.failed','restoration.completed','restoration.failed','asset.deleted','asset.expired'};assert keys==expected,(keys,expected)
print(json.dumps({'models':reports,'rabbitmq_routing_keys':sorted(keys),'local_validation':'PASS','bpmn_io_import':'NOT RUN','omg_xsd_validation':'NOT RUN'},indent=2))
