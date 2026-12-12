from pathlib import Path
from lxml import etree as E
import math, textwrap, heapq, itertools, json, re, sys
import cairosvg
BASE=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
NS={'bpmn':'http://www.omg.org/spec/BPMN/20100524/MODEL','bpmndi':'http://www.omg.org/spec/BPMN/20100524/DI','dc':'http://www.omg.org/spec/DD/20100524/DC','di':'http://www.omg.org/spec/DD/20100524/DI','xsi':'http://www.w3.org/2001/XMLSchema-instance'}
def tag(s): a,b=s.split(':');return '{'+NS[a]+'}'+b
def el(p,s,**kw):return E.SubElement(p,tag(s),**{k:str(v) for k,v in kw.items()})
# declarative model. Pool lanes identify the responsible service; black box pools are external/context only.
class Model:
 def __init__(self,id,title,cols):self.id=id;self.title=title;self.cols=cols;self.pools=[];self.nodes={};self.seq=[];self.msg=[];self.notes=[]
 def pool(self,id,name,rows=0):self.pools.append(dict(id=id,name=name,rows=rows));return id
 def n(self,p,id,col,row,kind,label,doc='',timer=None):
  assert id not in self.nodes;self.nodes[id]=dict(p=p,id=id,col=col,row=row,kind=kind,label=label,doc=doc,timer=timer);return id
 def chain(self,*ids):
  for a,b in zip(ids,ids[1:]):self.f(a,b)
 def f(self,a,b,label=''):self.seq.append((a,b,label))
 def m(self,a,b,label):self.msg.append((a,b,label))
 def context(self,actor='User'):
  self.pool('U',actor);self.pool('G','API Gateway — V04 security boundary')
  self.m('U','G','Public request');self.m('G','U','HTTP response');self.note('Gateway is black-box context here: validates JWT and calls Identity for active session on protected routes, rejects unauthorized/unavailable requests before forwarding (BP-01). Service independently enforces JWT, role and ownership as applicable.')
 def request(self,start,end):self.m('G',start,'Authorized API request');self.m(end,'G','HTTP response')
 def add(self,p,items):
  for item in items:self.n(p,*item)
 def note(self,t):self.notes.append(t)
M=[]
def model(id,t,c):m=Model(id,t,c);M.append(m);return m
m=model('BPMN-01-identity','BP-01 | Identity and authentication',9);m.pool('U','Visitor / User');m.pool('G','API Gateway',3);m.pool('I','Identity Service',5)
m.add('G', [('gs',0,1,'ms','Request received'),('jwt',1,1,'task','Classify route; validate JWT if required'),('prot',2,1,'xor','Protected request?'),('session',3,0,'task','Call Identity: active session'),('auth',4,0,'xor','Valid session?'),('route',5,1,'task','Forward to Identity'),('ge',7,1,'end','Return HTTP response'),('denied',5,0,'end','401 / 403 / 503')]);m.chain('gs','jwt','prot');m.f('prot','session','Yes');m.chain('session','auth');m.f('auth','denied','No / unavailable');m.f('auth','route','Yes');m.f('prot','route','No');m.chain('route','ge')
m.add('I',[('ss',0,0,'ms','Session check'),('sv',1,0,'task','Validate session, active user, current roles'),('se',2,0,'end','Session decision'),('is',0,2,'ms','Identity API request'),('check',1,2,'task','Validate input, Origin / CSRF and role as applicable'),('action',2,2,'xor','Operation?'),('reg',3,0,'task','Register ROLE_USER; normalize email; Argon2id'),('login',3,1,'task','Throttle; verify credentials; issue session / JWT'),('refresh',3,2,'task','Throttle; rotate refresh token atomically'),('logout',3,3,'task','Revoke session; clear cookies'),('profile',3,4,'task','Read / update own profile'),('join',5,2,'xor',''),('out',6,2,'task','Return DTO / cookies or error'),('ie',7,2,'end','Response ready')]);m.chain('ss','sv','se');m.chain('is','check','action');
for t,l in [('reg','Register'),('login','Login'),('refresh','Refresh'),('logout','Logout'),('profile','Profile')]:m.f('action',t,l);m.f(t,'join')
m.chain('join','out','ie');m.m('U','gs','HTTP request');m.m('session','ss','POST session/validate');m.m('se','session','Session result');m.m('route','is','Forward auth/profile');m.m('ie','route','HTTP result');m.m('ge','U','HTTP response');m.m('denied','U','Problem Details');m.note('Gateway validates JWT before authoritative session check on protected routes; failed validation stops forwarding. Browser refresh/logout use signed CSRF and Origin rules; register/login limits and cookie scopes follow baseline §5. No auto-login on register.')
# fix gateway JWT rejection semantics in doc, protected route branch handled by session task
m=model('BPMN-02-assets','BP-02 | Image acquisition and workspace',9);m.context();m.pool('A','Asset Service',4)
m.add('A',[('s',0,1,'ms','Asset request'),('a',1,1,'task','Validate JWT, ROLE_USER and principal'),('op',2,1,'xor','Operation?'),('validate',3,0,'task','Validate signature, one frame, size and dimensions'),('ok',4,0,'xor','Valid input?'),('sanitize',5,0,'task','Sanitize metadata; orientation once (EC-01)'),('mode',6,0,'xor','Storage mode?'),('tmp',7,0,'task','Store private original + metadata; expiry +24h'),('per',7,1,'task','Store private original + metadata; no expiry'),('list',3,1,'task','List owned available persistent originals'),('read',3,2,'task','Read owned available original / preview'),('bad',5,2,'task','Return validation or access error'),('merge',8,1,'xor',''),('end',8,3,'end','HTTP outcome')]);m.chain('s','a','op');m.f('op','validate','Upload');m.f('op','list','List');m.f('op','read','Read / preview');m.chain('validate','ok');m.f('ok','sanitize','Yes');m.f('ok','bad','No');m.chain('sanitize','mode');m.f('mode','tmp','TEMPORARY');m.f('mode','per','PERSISTENT');
for a in ['tmp','per','list','read','bad']:m.f(a,'merge')
m.chain('merge','end');m.request('s','end');m.note('All service tasks fail closed on invalid role/ownership or unavailable dependency; only the Asset Service accesses private SeaweedFS. Reject 400/413/415; output stored original remains distinct from inference result. Restored result access is BP-04; deletion BP-06.')
m=model('BPMN-03-restoration','BP-03 | Asynchronous restoration',12);m.context();m.pool('R','Restoration Service',5);m.pool('A','Asset Service',3);m.pool('W','Inference Service (Python)',2)
m.add('R',[('submit',0,0,'ms','Submit restoration'),('validate',1,0,'task','Validate role, owner, source and model'),('reserve',2,0,'task','Pin version; reserve source with job ID'),('eligible',3,0,'xor','Eligible + reserved?'),('reject',4,1,'end','Reject request'),('commit',4,0,'task','Atomically commit job, attempt 1, outbox'),('committed',5,0,'xor','Commit confirmed?'),('accepted',6,0,'end','202 + Location'),('rollback',6,1,'task','Release only confirmed rollback; otherwise reconcile'),('error',7,1,'end','Error / ambiguous commit'),('tick',0,2,'timer','Outbox poll','','R/PT1S'),('publish',1,2,'task','Publish eligible command; confirms + mandatory'),('confirmed',2,2,'xor','Routable confirm?'),('mark',3,2,'task','Mark outbox published'),('pdone',4,2,'end','Published'),('hold',3,3,'end','Retain outbox; retry later'),('started',5,2,'ms','inference.started'),('set',6,2,'task','Lock job; set PROCESSING + started_at once if eligible'),('sdone',7,2,'end','ACK / no-op'),('success',5,3,'ms','inference.succeeded'),('fence',6,3,'task','Lock job; validate current attempt, deadline, result'),('valid',7,3,'xor','Eligible success?'),('complete',8,3,'task','Commit COMPLETED + terminal outbox'),('ack',9,3,'end','ACK'),('stale',8,4,'end','ACK stale / duplicate'),('fail',5,4,'ms','inference.failed'),('handoff',6,4,'task','Process failure per BP-05'),('fdone',7,4,'end','ACK after commit'),('termTick',9,2,'timer','Terminal outbox poll','','R/PT1S'),('termPub',10,2,'task','Publish terminal outbox; confirm or retain'),('termEnd',11,2,'end','Outbox cycle')]);m.chain('submit','validate','reserve','eligible');m.f('eligible','commit','Yes');m.f('eligible','reject','No');m.chain('commit','committed');m.f('committed','accepted','Yes');m.f('committed','rollback','No / ambiguous');m.chain('rollback','error');m.chain('tick','publish','confirmed');m.f('confirmed','mark','Yes');m.chain('mark','pdone');m.f('confirmed','hold','No');m.chain('started','set','sdone');m.chain('success','fence','valid');m.f('valid','complete','Yes');m.chain('complete','ack');m.f('valid','stale','No');m.chain('fail','handoff','fdone');m.chain('termTick','termPub','termEnd')
m.add('A',[('meta',0,0,'ms','Source lookup'),('md',1,0,'task','Check owner and source availability'),('me',2,0,'end','Metadata / error'),('rs',3,0,'ms','Reserve source'),('rt',4,0,'task','Lock source; create / replay reservation'),('re',5,0,'end','Reservation / error'),('rel',7,0,'ms','Confirmed rollback release'),('relT',8,0,'task','Release reservation only if authorized'),('relE',9,0,'end','Release response'),('fetch',1,1,'ms','Content request'),('fetchT',2,1,'task','Check job/source reservation; stream private bytes'),('fetchE',3,1,'end','Bytes / error'),('result',5,1,'ms','Result registration'),('resultT',6,1,'task','Validate PNG; unique job/attempt; inherit owner/mode'),('resultE',7,1,'end','Result ID / error'),('terminal',9,2,'ms','restoration.completed'),('life',10,2,'task','Apply terminal retention per BP-06'),('lifeE',11,2,'end','ACK')]);m.chain('meta','md','me');m.chain('rs','rt','re');m.chain('rel','relT','relE');m.chain('fetch','fetchT','fetchE');m.chain('result','resultT','resultE');m.chain('terminal','life','lifeE')
m.add('W',[('ws',0,0,'ms','restoration.requested'),('parse',1,0,'task','Validate command; pin model / attempt'),('startpub',2,0,'task','Publish Started; require confirm'),('get',3,0,'task','Fetch reserved source'),('infer',4,0,'task','Orient once; grayscale; 64×64; normalize; infer'),('store',5,0,'task','Validate finite PNG; register result'),('wok',6,0,'xor','Processing succeeded?'),('sucpub',7,0,'task','Publish Succeeded; require confirm'),('fp',7,1,'task','Publish Failed; require confirm'),('ackw',9,0,'xor','Outcome confirmed?'),('we',10,0,'end','ACK command'),('redeliver',10,1,'end','Reject / redeliver same attempt'),('badcmd',2,1,'end','Malformed → DLQ')]);m.chain('ws','parse','startpub','get','infer','store','wok');m.f('wok','sucpub','Yes');m.f('wok','fp','No');m.f('sucpub','ackw');m.f('fp','ackw');m.f('ackw','we','Yes');m.f('ackw','redeliver','No');
# early failures explicitly model an XOR for command validity and each dependency in task documentation (exception handling collapsed in success/failure gateway)
m.nodes['parse']['doc']='Malformed command is rejected without requeue (DLQ); valid command proceeds. See EC-07/12.';m.nodes['startpub']['doc']='Do not compute until Started positively confirmed and routable; failure rejects/requeues same delivery. No business attempt increment.';m.nodes['get']['doc']='On failure skip later work and publish classified InferenceFailed (as in BP-05); collapsed failure handling shown at processing outcome.';m.nodes['infer']['doc']='Use pinned trusted checkpoint, CPU, eval/inference_mode; output finite 64x64 grayscale. On failure skip registration and publish InferenceFailed.';m.nodes['store']['doc']='On failure publish InferenceFailed; no result exposed before official authorization.'
# remove unreachable badcmd; replace parse with explicit gateway + branch using available row; preserve other nodes by using parse itself as task and add gateway in row1
m.n('W','cmdok',1,1,'xor','Valid command?');m.seq.remove(('parse','startpub',''));m.f('parse','cmdok');m.f('cmdok','startpub','Yes');m.f('cmdok','badcmd','No');m.n('W','startok',3,1,'xor','Started confirmed?');m.seq.remove(('startpub','get',''));m.f('startpub','startok');m.f('startok','get','Yes');m.f('startok','redeliver','No');
m.request('submit','accepted');m.m('reject','G','HTTP error');m.m('error','G','HTTP error');m.m('validate','meta','GET internal asset');m.m('me','validate','Metadata / error');m.m('reserve','rs','POST reservation');m.m('re','reserve','Reservation / error');m.m('rollback','rel','DELETE reservation (confirmed rollback)');m.m('relE','rollback','204 / error');m.m('publish','ws','RabbitMQ: restoration.requested');m.m('startpub','started','RabbitMQ: inference.started');m.m('get','fetch','GET source content');m.m('fetchE','get','Bytes / error');m.m('store','result','POST result');m.m('resultE','store','Result ID / error');m.m('sucpub','success','RabbitMQ: inference.succeeded');m.m('fp','fail','RabbitMQ: inference.failed');m.m('termPub','terminal','RabbitMQ: restoration.completed');m.note('Message arrows show logical delivery through RabbitMQ, not synchronous calls or a new broker participant. Outbox poll paths are independent timer-started processes; pending queue wait is excluded from deadline. BP-05 details failure/timeout and retry; BP-06 details terminal retention. Started may arrive late; eligible success from PENDING is allowed. EC-02/04/05/06/07/10/11/12 remain open.')
m=model('BPMN-04-results','BP-04 | Status, history and result consultation',10);m.context();m.pool('R','Restoration Service',3);m.pool('A','Asset Service',3)
m.add('R',[('s',0,0,'ms','Job / model request'),('auth',1,0,'task','Validate JWT and ROLE_USER; owner on jobs'),('op',2,0,'xor','Operation?'),('history',3,0,'task','List owned persistent history'),('status',3,1,'task','Read owned job; status / availability / retry flags'),('models',3,2,'task','List available pinned models'),('merge',5,1,'xor',''),('reply',6,1,'end','DTO / error'),('oa',7,0,'ms','Official result check'),('verify',8,0,'task','Verify job COMPLETED; result ID, owner, completedAt'),('oe',9,0,'end','Authority / 404')]);m.chain('s','auth','op');
for i,l in [('history','History'),('status','Status'),('models','Models')]:m.f('op',i,l);m.f(i,'merge')
m.chain('merge','reply');m.chain('oa','verify','oe')
m.add('A',[('as',0,1,'ms','Metadata / preview / download'),('check',1,1,'task','Validate role, owner, AVAILABLE and expiry'),('type',2,1,'xor','Restored asset?'),('official',3,0,'task','Check official result via Restoration'),('ok',4,0,'xor','Authorized and unexpired?'),('deny',5,0,'end','404 / 503'),('serve',5,1,'task','Return metadata or stream private object'),('ae',6,1,'end','200 / error')]);m.chain('as','check','type');m.f('type','official','Yes');m.chain('official','ok');m.f('ok','deny','No');m.f('ok','serve','Yes');m.f('type','serve','No');m.chain('serve','ae');m.request('s','reply');m.request('as','ae');m.m('deny','G','Problem Details');m.m('official','oa','GET result-authorization');m.m('oe','official','Official result / error');m.note('Frontend polls status every 2s until terminal; transient error backs off, no blind POST retry. Compare/download use existing Asset endpoints; no direct S3 URLs. Non-official results are never visible; asset flags advisory and actual read rechecks expiry and authority. No administrator bypass.')
m=model('BPMN-05-retry','BP-05 | Failure, deadline and retry',12);m.context();m.pool('R','Restoration Service',5);m.pool('W','Inference Service — RabbitMQ delivery context');m.pool('A','Asset Service',2)
m.add('R',[('fs',0,0,'ms','inference.failed'),('ts',0,1,'timer','Recovery every 10s','','R/PT10S'),('scan',1,1,'task','Find PROCESSING attempts beyond 60s'),('found',2,1,'xor','Expired attempt?'),('none',3,1,'end','No work'),('merge',3,0,'xor',''),('check',4,0,'task','Lock job; recheck current attempt, deadline and classification'),('valid',5,0,'xor','Eligible failure?'),('ignore',6,1,'end','Stale / duplicate no-op'),('budget',6,0,'xor','Transient and attempts left?'),('next',7,0,'task','Close attempt; commit next PENDING + delayed outbox'),('queued',8,0,'end','ACK / retry scheduled'),('failed',7,1,'task','Commit FAILED + terminal outbox'),('done',8,1,'end','ACK / terminal failure'),('tick',0,2,'timer','Outbox poll','','R/PT1S'),('due',1,2,'xor','Eligible record due?'),('notdue',2,3,'end','No work'),('pub',2,2,'task','Publish command / terminal event; confirm'),('confirm',3,2,'xor','Routable confirm?'),('mark',4,2,'task','Mark published'),('pend',4,3,'end','Retain; retry later'),('published',5,2,'end','Published'),('manual',0,4,'ms','Manual retry request'),('verify',1,4,'task','Check owner; FAILED; retryable; pinned model available'),('source',2,4,'task','Check source and reserve with new job ID'),('eligible',3,4,'xor','Eligible + reserved?'),('reject',4,3,'end','Reject request'),('new',4,4,'task','Commit new job + attempt 1 + outbox; parent unchanged'),('commitok',5,4,'xor','Commit confirmed?'),('accepted',6,4,'end','202 + Location'),('release',6,3,'task','Release only confirmed rollback; otherwise reconcile'),('err',7,3,'end','Error / ambiguous commit')]);m.chain('ts','scan','found');m.f('found','none','No');m.f('found','merge','Yes');m.f('fs','merge');m.chain('merge','check','valid');m.f('valid','ignore','No');m.f('valid','budget','Yes');m.f('budget','next','Yes: +5s / +15s');m.chain('next','queued');m.f('budget','failed','No');m.chain('failed','done');m.chain('tick','due');m.f('due','notdue','No');m.f('due','pub','Yes');m.chain('pub','confirm');m.f('confirm','mark','Yes');m.chain('mark','published');m.f('confirm','pend','No');m.chain('manual','verify','source','eligible');m.f('eligible','reject','No');m.f('eligible','new','Yes');m.chain('new','commitok');m.f('commitok','accepted','Yes');m.f('commitok','release','No / ambiguous');m.chain('release','err')
m.add('A',[('as',0,0,'ms','Source / reservation request'),('reserve',1,0,'task','Check ownership, availability; lock source; reserve'),('ae',2,0,'end','Metadata / reservation / error'),('rs',4,0,'ms','Confirmed rollback release'),('rt',5,0,'task','Release reservation'),('re',6,0,'end','Release response'),('terminal',7,1,'ms','restoration.failed'),('life',8,1,'task','Release once; extend expiry per BP-06'),('le',9,1,'end','ACK')]);m.chain('as','reserve','ae');m.chain('rs','rt','re');m.chain('terminal','life','le');m.m('W','fs','RabbitMQ: inference.failed');m.m('pub','W','RabbitMQ: restoration.requested');m.m('pub','terminal','RabbitMQ: restoration.failed');m.request('manual','accepted');m.m('reject','G','HTTP error');m.m('err','G','HTTP error');m.m('source','as','GET source + POST reservation');m.m('ae','source','Metadata / reservation / error');m.m('release','rs','DELETE reservation (confirmed rollback)');m.m('re','release','204 / error');m.note('Maximum three total business attempts; next attempt eligible after 5s then 15s, stored via available_at. Deadline starts on eligible InferenceStarted; queue wait excluded; no processing lease or claim. Recovery scan closes only still-current expired attempt. Broker delivery retries do not increment business attempts. Unknown/malformed messages go to explicit error/DLQ handling per contract; well-formed stale events are ACK no-ops. Stuck PENDING, orphan reservation and orphan object require operator reconciliation; no blind replay. Exact deadline boundary EC-02 and broker count EC-07 pending.')
# avoid collision reject and notdue/pend already same row4,3 as pend -> move reject
m.nodes['reject']['col']=8;m.nodes['reject']['row']=4
m=model('BPMN-06-retention','BP-06 | Deletion, expiration and retention',12);m.context();m.pool('A','Asset Service',5);m.pool('R','Restoration Service',2)
m.add('A',[('manual',0,0,'ms','DELETE asset'),('owner',1,0,'task','Validate JWT, ROLE_USER, ownership'),('timer',0,1,'timer','Cleanup every 5 min','','R/PT5M'),('scan',1,1,'task','Find expired TEMPORARY or DELETING'),('merge',2,0,'xor',''),('lock',3,0,'task','Lock original; check active reservations and expiry'),('eligible',4,0,'xor','Eligible for deletion?'),('skip',5,1,'end','409 / skip / authorized repeat'),('mark',5,0,'task','Mark DELETING durably; original schedules children'),('reply',6,1,'end','202 / 204 for manual request'),('work',0,2,'timer','Cleanup / delete retry','','R/PT5M'),('find',1,2,'task','Find DELETING assets'),('object',2,2,'task','Delete private object; confirm absence'),('ok',3,2,'xor','Object absent?'),('later',4,3,'end','Keep DELETING; retry later'),('finish',4,2,'task','Commit DELETED + lifecycle outbox; keep metadata'),('de',5,2,'end','Deletion recorded'),('completed',0,4,'ms','restoration.completed'),('failed',0,3,'ms','restoration.failed'),('join',2,4,'xor',''),('reserved',3,4,'task','Lock source; locate job reservation'),('present',4,4,'xor','Reservation exists?'),('noop',5,3,'end','ACK duplicate / no-op'),('update',5,4,'task','Release once; update expiry atomically from terminalAt'),('te',6,4,'end','ACK after commit'),('tick',7,2,'timer','Outbox poll','','R/PT1S'),('pub',8,2,'task','Publish deleted / expired; confirm or retain'),('pe',9,2,'end','Publisher cycle')]);m.chain('manual','owner','merge');m.chain('timer','scan','merge');m.chain('merge','lock','eligible');m.f('eligible','skip','No');m.f('eligible','mark','Yes');m.chain('mark','reply');m.chain('work','find','object','ok');m.f('ok','later','No');m.f('ok','finish','Yes');m.chain('finish','de');m.f('completed','join');m.f('failed','join');m.chain('join','reserved','present');m.f('present','noop','No');m.f('present','update','Yes');m.chain('update','te');m.chain('tick','pub','pe')
m.nodes['scan']['doc']='Only process expired temporary AVAILABLE assets in the eligibility branch; DELETING items are handled by cleanup/delete retry branch. Persistent assets do not auto-expire.';m.nodes['reply']['label']='Deletion scheduled / HTTP outcome if manual';m.nodes['update']['doc']='TEMPORARY original expires max(existing,terminalAt+24h); official result expires at terminalAt+24h. PERSISTENT expiry stays null. No duplicate extension; non-official result cleanup per EC-03 decision register.'
m.add('R',[('del',0,0,'ms','asset.deleted'),('exp',0,1,'ms','asset.expired'),('joinR',2,0,'xor',''),('flags',3,0,'task','Update matching job availability flags; keep terminal status'),('rend',4,0,'end','ACK after commit'),('outTick',7,1,'timer','Terminal outbox poll','','R/PT1S'),('outPub',8,1,'task','Publish completed / failed; confirm or retain'),('outEnd',9,1,'end','Publisher cycle')]);m.f('del','joinR');m.f('exp','joinR');m.chain('joinR','flags','rend');m.chain('outTick','outPub','outEnd');m.request('manual','reply');m.m('skip','G','409 / repeat response if manual');m.m('pub','del','RabbitMQ: asset.deleted');m.m('pub','exp','RabbitMQ: asset.expired');m.m('outPub','completed','RabbitMQ: restoration.completed');m.m('outPub','failed','RabbitMQ: restoration.failed');m.note('Manual request and timer scan share a serialized eligibility rule; the HTTP response is only returned for manual trigger. Marking DELETING and actual S3 removal are separate durable stages. Original deletion schedules children; deleting a result preserves original. Temporary unused expiry upload+24h; any reservation protects source. Official result effective expiry is completion+24h even if terminal event delayed. Exact reason codes, non-official expiry and event races follow EC-03/04/12.')
m=model('BPMN-07-admin','BP-07 | Administrative account management',10);m.context('Administrator');m.pool('I','Identity Service',3)
m.add('I',[('s',0,1,'ms','Admin request'),('auth',1,1,'task','Validate JWT, active session, ROLE_ADMIN'),('allowed',2,1,'xor','Authorized?'),('deny',3,2,'end','401 / 403 / 503'),('op',3,1,'xor','Operation?'),('list',4,0,'task','List users; paginated; no credentials'),('lock',4,1,'task','Serialize admin change; revalidate actor and target'),('safe',5,1,'xor','Allowed desired state?'),('bad',6,2,'end','400 / 404 / 409'),('changed',6,1,'xor','Actual change?'),('update',7,0,'task','Atomically change role/status and revoke target sessions'),('same',7,1,'task','No-op; preserve sessions'),('merge',8,0,'xor',''),('e',9,0,'end','200 response')]);m.chain('s','auth','allowed');m.f('allowed','deny','No');m.f('allowed','op','Yes');m.f('op','list','List');m.f('op','lock','Role / status');m.chain('lock','safe');m.f('safe','bad','No');m.f('safe','changed','Yes');m.f('changed','update','Yes');m.f('changed','same','No');
for t in ['list','update','same']:m.f(t,'merge')
m.chain('merge','e');m.request('s','e');m.m('deny','G','Problem Details');m.m('bad','G','Problem Details');m.note('No self-suspension or self-role change; at least one role per user and one active admin; transaction serialized including bootstrap. No-op update does not revoke sessions. Reactivation requires fresh login. Admin has no implicit access to images.')
# Refine BP-03: explicit early-failure branches and separate confirm gates; source and result calls are part of one bounded attempt.
m=M[2]; oldw={n for n,v in m.nodes.items() if v['p']=='W'};m.nodes={n:v for n,v in m.nodes.items() if n not in oldw};m.seq=[x for x in m.seq if x[0] not in oldw and x[1] not in oldw];m.msg=[x for x in m.msg if x[0] not in oldw and x[1] not in oldw];next(p for p in m.pools if p['id']=='W')['rows']=3
m.add('W',[('ws',0,0,'ms','restoration.requested'),('parse',1,0,'task','Validate command and pinned model/attempt'),('cmdok',2,0,'xor','Valid command?'),('badcmd',2,1,'end','Reject malformed → DLQ'),('startpub',3,0,'task','Publish Started; require confirm'),('startok',4,0,'xor','Started confirmed?'),('redeliver0',4,1,'end','Reject / redeliver same attempt'),('exec',5,0,'task','Execute bounded attempt: fetch, preprocess, infer, register if valid','Fetch reserved content using scoped REST; orientation exactly once; alpha over black, grayscale, bilinear 64×64, normalize [0,1]; CPU pinned model, eval/inference_mode; finite output grayscale PNG; register only if processing succeeds. On any failure skip remaining work and classify failure. EC-01/02/11 design selected; EC-10 actual models conditional.'),('wok',6,0,'xor','Processing succeeded?'),('sucpub',7,0,'task','Publish Succeeded; require confirm'),('fp',7,1,'task','Publish classified Failed; require confirm'),('joinW',8,0,'xor',''),('ackw',9,0,'xor','Outcome confirmed?'),('we',10,0,'end','ACK command'),('redeliver',10,1,'end','Reject / redeliver same attempt')]);m.chain('ws','parse','cmdok');m.f('cmdok','badcmd','No');m.f('cmdok','startpub','Yes');m.chain('startpub','startok');m.f('startok','redeliver0','No');m.f('startok','exec','Yes');m.chain('exec','wok');m.f('wok','sucpub','Yes');m.f('wok','fp','No');m.f('sucpub','joinW');m.f('fp','joinW');m.chain('joinW','ackw');m.f('ackw','we','Yes');m.f('ackw','redeliver','No');m.m('publish','ws','RabbitMQ: restoration.requested');m.m('startpub','started','RabbitMQ: inference.started');m.m('exec','fetch','GET source content');m.m('fetchE','exec','Bytes / error');m.m('exec','result','POST result (if valid)');m.m('resultE','exec','Result ID / error');m.m('sucpub','success','RabbitMQ: inference.succeeded');m.m('fp','fail','RabbitMQ: inference.failed')
# BP-01 separate invalid JWT branch and route guard
m=M[0];m.nodes['jwt']['label']='Classify public / protected route';m.nodes['session']['label']='Validate JWT then call Identity session check';m.nodes['session']['doc']='Invalid JWT fails closed without calling Identity. If valid, call scoped session validation; reject invalid/expired/suspended/role mismatch or dependency outage.';m.nodes['auth']['label']='JWT and session valid?';m.nodes['check']['doc']='On validation failure return Problem Details without performing requested operation.';m.nodes['action']['doc']='Operation only if applicable validation succeeds; otherwise return error.';m.n('I','bad',4,4,'task','Reject invalid input / Origin / CSRF / role');m.f('action','bad','Invalid');m.f('bad','join')
# BP-02 auth gate, explicitly fail closed
m=M[1];m.n('A','allow',2,2,'xor','Authorized?');m.seq.remove(('a','op',''));m.f('a','allow');m.f('allow','op','Yes');m.f('allow','bad','No');m.nodes['read']['doc']='For restored assets use BP-04 official authorization flow.'
# BP-04 explicitly reject unauthorized/expired before continuing
m=M[3];m.n('A','aok',2,2,'xor','Owned and available?');m.seq.remove(('check','type',''));m.f('check','aok');m.f('aok','type','Yes');m.f('aok','deny','No');m.nodes['auth']['doc']='Unauthorized requests return error and do not access jobs/models; operation branch only on success.';m.n('R','denied',4,2,'end','401 / 403 / 404');m.f('op','denied','Unauthorized');m.m('denied','G','Problem Details')
# BP-06 separate the manual/timer response explicitly instead of unconditional HTTP message from timer branch.
m=M[5];m.nodes['scan']['label']='Find expired TEMPORARY AVAILABLE assets';m.nodes['skip']['label']='Not eligible; skip or respond if manual';m.nodes['skip']['kind']='task';m.nodes['reply']['kind']='xor';m.nodes['reply']['label']='Manual request?';m.n('A','replyerr',6,0,'xor','Manual request?');m.n('A','skipEnd',7,0,'end','Timer: skip');m.n('A','manualError',8,0,'end','409 / 404 / repeat');m.n('A','timerEnd',7,1,'end','Timer: scheduled');m.n('A','manualEnd',8,1,'end','202 / authorized 204');m.f('skip','replyerr');m.f('replyerr','skipEnd','No');m.f('replyerr','manualError','Yes');m.f('reply','timerEnd','No');m.f('reply','manualEnd','Yes');m.msg=[a for a in m.msg if a[0] not in ('reply','skip')];m.m('manualEnd','G','HTTP response');m.m('manualError','G','Problem Details / repeat response');m.nodes['lock']['doc']='Serialize with reservation acquisition and release under original asset row lock. Manual deletion checks ownership; timer skips persistent/nonexpired/reserved originals. Result-only deletion does not delete source.'
# BP-06 ensure timer scan and user request do not delete on failed auth: merge only if validated; explicit branch
m.n('A','ownerOK',2,1,'xor','Owner / role valid?');m.seq.remove(('owner','merge',''));m.f('owner','ownerOK');m.f('ownerOK','merge','Yes');m.f('ownerOK','manualError','No');m.nodes['manualError']['label']='401 / 403 / 404 / 409 / repeat';m.nodes['manualError']['doc']='Unauthorized / not owned / active reservation, or an authorized repeat according to EC-12.'
# Final source-level refinements: validate eligibility before reserving, and distinguish malformed messages from stale outcomes.
m=M[2];m.n('R','pre',2,1,'xor','Valid owner/source/model?');m.seq.remove(('validate','reserve',''));m.f('validate','pre');m.f('pre','reserve','Yes');m.f('pre','reject','No');m.nodes['validate']['doc']='Authenticate caller and ROLE_USER, check owner/source via internal Asset metadata, validate mode/model before reserve. No remote I/O inside locked job transaction.';m.nodes['rollback']['doc']='Release only on confirmed rollback when acquire is known complete; no release after ambiguous commit. Manual reconciliation otherwise.';m.nodes['set']['doc']='Valid current attempt sets started_at once; stale/duplicate well-formed events ACK no-op. Malformed events reject to DLQ, not business failure; exact timing EC-02.';m.n('R','invalidOutcome',9,4,'end','Malformed → DLQ');m.f('valid','invalidOutcome','Malformed');m.nodes['valid']['doc']='Yes only for eligible, valid success; No for well-formed stale or duplicate; malformed payload is rejected without requeue.';m.nodes['handoff']['doc']='BP-05 represents the same consumer handler, not a new message or second consumer. ACK after commit or well-formed stale no-op; malformed rejected.';m.note('The two Restoration timer paths depict distinct record types handled by the SAME one-second outbox publisher; no additional scheduler, consumer or queue is introduced. Terminal success message is shown here; terminal failure in BP-05. REST calls use scoped credentials.')
m=M[4];m.n('R','pre',1,3,'xor','Failed job eligible?');m.seq.remove(('verify','source',''));m.f('verify','pre');m.f('pre','source','Yes');m.f('pre','reject','No');m.n('R','malformed',5,1,'end','Malformed → DLQ');m.f('valid','malformed','Malformed');m.nodes['valid']['doc']='No = well-formed stale/duplicate or no longer eligible; malformed = invalid classification/message, reject without requeue.';m.nodes['pub']['doc']='Publish only the routing key of the selected eligible outbox record; retry command OR terminal failure, not both. Keep outbox if broker unavailable or message unroutable.';m.nodes['check']['doc']='Validate against current attempt under job lock and classify transient/permanent from canonical error codes. Timeout scan rechecks deadline under lock. No remote calls inside locked transaction.'
m=M[5];m.nodes['pub']['doc']='Publish only selected lifecycle event; mark outbox published after positive routable confirmation, otherwise retain and retry.';m.nodes['outPub']['doc']='Publish only selected terminal event; mark published after positive routable confirmation.';m.note('The two Asset five-minute paths represent branches of one cleanup scheduler, not additional schedulers. All outbox views across BP-03/05/06 describe one publisher per owning service; messages are conditional on the selected outbox routing key.')
# P00.08 selected edge-case semantics; topology unchanged.
M[0].note('EC-08/09/14: atomic bounded throttling; trusted proxy; public cookie paths and signed session-bound CSRF; Gateway overwrites private credential; fail closed.')
M[1].nodes['sanitize']['label']='Apply EXIF in Asset; strip metadata; recheck limits'
M[1].nodes['sanitize']['doc']='EC-01: apply EXIF transforms once before stripping, re-encode without resizing, recheck sanitized dimensions and bytes. Inference never rotates.'
M[2].nodes['set']['doc']='EC-02: under job lock set started_at to authoritative Restoration UTC receipt clock once; early eligible outcome fallback; duplicates no-op.'
M[2].nodes['fence']['doc']='Current eligible attempt; now strictly before started_at+60s; early eligible outcome accepted while PENDING; stale no-op. Never reset known source deletion.'
M[2].nodes['exec']['doc']='Asset already oriented; alpha over black, grayscale, bilinear 64x64, normalize. CPU child execution, monotonic 60s budget; Pika owning I/O thread responsive. EC-10 actual weights conditional.'
M[2].nodes['resultT']['doc']='EC-06: fresh key, PUT outside lock; lock source, recheck reservation and unique binding; replay matching AVAILABLE row only. Temporary result provisional 24h.'
M[2].note('EC-02/04/11: strict receipt-clock deadline; flags advisory, known false monotonic; worker child killed/reaped on timeout, owner channel ACK after confirmation.')
M[3].note('EC-03/04: public result read checks local AVAILABLE/expiry, official job/owner/ID, then rechecks local state before S3 streaming; flags advisory.')
M[4].note('EC-02/07/12: timeout at equality; 5s/15s backoff; counted broker reject candidate must be verified, not a business attempt. Manual retry creates new job.')
M[5].nodes['update']['doc']='EC-03: terminal event releases reservation once; original max(existing,terminalAt+24h), official temporary result terminalAt+24h, unofficial provisional expiry; persistent NULL.'
M[5].nodes['flags']['doc']='EC-04: matching known source/result false monotonic. Early unmatched result deletion may leave advisory flag stale; public Asset read fails closed.'
M[5].note('EC-03/06/12: skip unofficial temp cleanup while reservation exists or authority unavailable; persistent unofficial manual. Commit DELETING before S3 DELETE; authenticated HEAD absence, then DELETED + outbox. Owned repeats 202/204.')
# Generate DI and a deterministic local SVG renderer, using the identical coordinates in XML.
from collections import defaultdict
GRID=10; DX=240; DY=160; LEFT=120; TOP=90
S='http://www.w3.org/2000/svg'
def se(p,kind,**kw):return E.SubElement(p,'{'+S+'}'+kind,**{k.replace('_','-'):str(v) for k,v in kw.items()})
def label_lines(s,w=24):return textwrap.wrap(s,w,break_long_words=False,break_on_hyphens=False) or ['']
def boxxy(x,y,w,h):return (x,y,w,h)
def inside(x,y,b,pad=0):a,c,w,h=b;return a-pad < x < a+w+pad and c-pad < y < c+h+pad

def build(m):
 # Use model prefix for IDs, stable across runs.
 pref='B'+m.id[5:7]+'_'; N=lambda x:pref+'Node_'+x; P=lambda x:pref+'Participant_'+x; PR=lambda x:pref+'Process_'+x; L=lambda x:pref+'Lane_'+x
 root=E.Element(tag('bpmn:definitions'),nsmap=NS,id=pref+'Definitions',targetNamespace='urn:medrestore:bpmn:'+m.id)
 # message definitions, one per communication; no new business message types (HTTP interactions are BPMN messages only).
 for i,(a,b,lab) in enumerate(m.msg):el(root,'bpmn:message',id=pref+f'Message_{i}',name=lab)
 ps={p['id']:p for p in m.pools}; poolid=lambda a:m.nodes[a]['p'] if a in m.nodes else a
 width=LEFT+DX*m.cols+80; y=TOP
 shapes={}; external={}; pbox={}; bounds={}; lanes={}; labels={}
 for p in m.pools:
  h=p['rows']*DY+50 if p['rows'] else 60
  pbox[p['id']]=(30,y,width-60,h)
  if p['rows']:
   lanes[p['id']]=(60,y,width-90,h)
   for a,v in m.nodes.items():
    if v['p']!=p['id']:continue
    cx=LEFT+v['col']*DX+90;cy=y+80+v['row']*DY
    w,h2=(180,80) if v['kind']=='task' else (50,50) if v['kind']=='xor' else (40,40)
    b=(cx-w/2,cy-h2/2,w,h2);bounds[a]=b
    if v['kind']!='task' and v['label']:
     lines=label_lines(v['label'],24);lw=min(200,max(100,max(map(len,lines))*7+14));lh=15*len(lines)+5;labels[a]=(cx-lw/2,cy+h2/2+5,lw,lh)
  y+=h+70
 diagramH=y+35
 # graph checks, flow ids
 incoming=defaultdict(list); outgoing=defaultdict(list); minc=defaultdict(list); mout=defaultdict(list)
 for i,(a,b,lab) in enumerate(m.seq):
  assert a in m.nodes and b in m.nodes and poolid(a)==poolid(b),(m.id,a,b)
  fid=pref+f'Flow_{i}';outgoing[a].append(fid);incoming[b].append(fid)
 for i,(a,b,lab) in enumerate(m.msg):
  assert poolid(a)!=poolid(b),(m.id,a,b);mout[a].append(i);minc[b].append(i)
 for a,v in m.nodes.items():
  kind=v['kind'];assert (not incoming[a] if kind in ('ms','timer') else bool(incoming[a])),(m.id,a,'incoming');assert (not outgoing[a] if kind=='end' else bool(outgoing[a])),(m.id,a,'outgoing');assert len(minc[a])==1 if kind=='ms' else True,(m.id,a,'message start')
  if kind=='end' and mout[a]:assert len(mout[a])==1,(m.id,a,'message end')
  if kind=='xor' and len(outgoing[a])>1:assert all(l for aa,bb,l in m.seq if aa==a),(m.id,a,'unlabeled branch')
 for p in m.pools:
  if not p['rows']:continue
  proc=el(root,'bpmn:process',id=PR(p['id']),name=p['name']+' — '+m.title,isExecutable='false');el(proc,'bpmn:documentation').text='Non-executable conceptual service process. Request/response service tasks abstract synchronous HTTP, broker-mediated messages show logical delivery. Each timer or message start is an independent trigger; database transactions and dependency errors follow approved baseline.'
  ls=el(proc,'bpmn:laneSet',id=pref+'LaneSet_'+p['id']); lane=el(ls,'bpmn:lane',id=L(p['id']),name=p['name'])
  for a,v in m.nodes.items():
   if v['p']==p['id']:el(lane,'bpmn:flowNodeRef').text=N(a)
  for a,v in m.nodes.items():
   if v['p']!=p['id']:continue
   kind=v['kind'];typ={'ms':'startEvent','timer':'startEvent','task':'serviceTask','xor':'exclusiveGateway','end':'endEvent'}[kind];attrs={'id':N(a)}
   if v['label']:attrs['name']=v['label']
   if kind=='xor':attrs['gatewayDirection']='Diverging' if len(outgoing[a])>1 and len(incoming[a])==1 else 'Converging' if len(incoming[a])>1 and len(outgoing[a])==1 else 'Mixed'
   n=el(proc,'bpmn:'+typ,**attrs)
   if v['doc']:el(n,'bpmn:documentation').text=v['doc']
   for f in incoming[a]:el(n,'bpmn:incoming').text=f
   for f in outgoing[a]:el(n,'bpmn:outgoing').text=f
   if kind=='ms':el(n,'bpmn:messageEventDefinition',id=pref+'Event_'+a,messageRef=pref+f'Message_{minc[a][0]}')
   if kind=='end' and mout[a]:el(n,'bpmn:messageEventDefinition',id=pref+'Event_'+a,messageRef=pref+f'Message_{mout[a][0]}')
   if kind=='timer':td=el(n,'bpmn:timerEventDefinition',id=pref+'Timer_'+a);el(td,'bpmn:timeCycle',**{tag('xsi:type'):'bpmn:tFormalExpression'}).text=v['timer']
  for i,(a,b,lab) in enumerate(m.seq):
   if poolid(a)!=p['id']:continue
   at={'id':pref+f'Flow_{i}','sourceRef':N(a),'targetRef':N(b)}
   if lab:at['name']=lab
   f=el(proc,'bpmn:sequenceFlow',**at)
   if m.nodes[a]['kind']=='xor' and len(outgoing[a])>1:el(f,'bpmn:conditionExpression',**{tag('xsi:type'):'bpmn:tFormalExpression','language':'urn:medrestore:business-rule'}).text=lab
 coll=el(root,'bpmn:collaboration',id=pref+'Collaboration',name=m.title)
 for note in m.notes:el(coll,'bpmn:documentation').text=note
 for p in m.pools:
  at={'id':P(p['id']),'name':p['name']}
  if p['rows']:at['processRef']=PR(p['id'])
  el(coll,'bpmn:participant',**at)
 for i,(a,b,lab) in enumerate(m.msg):el(coll,'bpmn:messageFlow',id=pref+f'MessageFlow_{i}',name=lab,sourceRef=N(a) if a in m.nodes else P(a),targetRef=N(b) if b in m.nodes else P(b),messageRef=pref+f'Message_{i}')
 di=el(root,'bpmndi:BPMNDiagram',id=pref+'Diagram',name=m.title);plane=el(di,'bpmndi:BPMNPlane',id=pref+'Plane',bpmnElement=pref+'Collaboration')
 def shape(bid,b,label=None,horiz=False):
  at={'id':bid+'_di','bpmnElement':bid};
  if horiz:at['isHorizontal']='true'
  s=el(plane,'bpmndi:BPMNShape',**at);el(s,'dc:Bounds',**dict(zip(('x','y','width','height'),b)))
  if label:el(el(s,'bpmndi:BPMNLabel'),'dc:Bounds',**dict(zip(('x','y','width','height'),label)))
 for p in m.pools:
  shape(P(p['id']),pbox[p['id']],horiz=True)
  if p['rows']:shape(L(p['id']),lanes[p['id']],horiz=True)
 for a,b in bounds.items():shape(N(a),b,labels.get(a))
 # Route orthogonally. A* on grid with obstacle inflation; penalties discourage overlapping prior flows.
 obstacles={k:tuple(int(round(z)) for z in b) for k,b in bounds.items()}; labelob={k:tuple(int(round(z)) for z in b) for k,b in labels.items()}
 occ=defaultdict(int); edgecoords=[]; label_used=list(labelob.values()); collision_count=0
 def point(b,side):x,y,w,h=b;return {'L':(x,y+h/2),'R':(x+w,y+h/2),'T':(x+w/2,y),'B':(x+w/2,y+h)}[side]
 def snap(p):return tuple(int(round(x/GRID)) for x in p)
 def route(a,b,ismsg,idx):
  nonlocal collision_count
  pa,pb=poolid(a),poolid(b);ba=bounds.get(a,pbox[pa]);bb=bounds.get(b,pbox[pb]);ac=(ba[0]+ba[2]/2,ba[1]+ba[3]/2);bc=(bb[0]+bb[2]/2,bb[1]+bb[3]/2)
  # black box attachment x aligns with peer if possible, but paired requests/replies are offset.
  if ismsg:
   sa='B' if bc[1]>ac[1] else 'T';sb='T' if sa=='B' else 'B'
   if a not in bounds and b not in bounds:xx=width/2+(-90 if idx%2==0 else 90);p0=(xx,ba[1]+(ba[3] if sa=='B' else 0));p1=(xx,bb[1]+(bb[3] if sb=='B' else 0))
   else:
    p0=point(ba,sa) if a in bounds else (max(100,min(width-70,bc[0]+(-40 if idx%2==0 else 40))),ba[1]+(ba[3] if sa=='B' else 0))
    p1=point(bb,sb) if b in bounds else (max(100,min(width-70,ac[0]+(-40 if idx%2==0 else 40))),bb[1]+(bb[3] if sb=='B' else 0))
   # avoid label under event by using horizontal port on event when downward message
   if a in bounds and a in labels and sa=='B':sa='R';p0=point(ba,sa)
   if b in bounds and b in labels and sb=='B':sb='L';p1=point(bb,sb)
  else:
   if abs(bc[0]-ac[0])>=120:sa='R' if bc[0]>ac[0] else 'L';sb='L' if sa=='R' else 'R'
   else:sa='B' if bc[1]>ac[1] else 'T';sb='T' if sa=='B' else 'B'
   if a in labels and sa=='B':sa='R'
   if b in labels and sb=='B':sb='L'
   p0=point(ba,sa);p1=point(bb,sb)
  dirs={'R':(1,0),'L':(-1,0),'T':(0,-1),'B':(0,1)}
  # port escape at 20px; snapped route points retain exact edge endpoints via short orthogonal stub.
  v0,v1=dirs[sa],dirs[sb];q0=(p0[0]+v0[0]*20,p0[1]+v0[1]*20);q1=(p1[0]+v1[0]*20,p1[1]+v1[1]*20);st=snap(q0);en=snap(q1)
  if not ismsg:_,py,_,ph=pbox[pa]; limits=(8,math.ceil((width-40)/GRID),math.ceil((py+12)/GRID),math.floor((py+ph-12)/GRID))
  else:limits=(7,math.ceil((width-40)/GRID),math.ceil((TOP-20)/GRID),math.floor((diagramH-55)/GRID))
  xmin,xmax,ymin,ymax=limits
  blocked=set()
  for k,ob in list(obstacles.items())+list(labelob.items()):
   # do not exclude target/source nodes; route starts outside inflated border; their labels remain obstacles.
   x,y,w,h=ob
   for i in range(max(xmin,math.ceil((x-7)/GRID)),min(xmax,math.floor((x+w+7)/GRID))+1):
    for j in range(max(ymin,math.ceil((y-7)/GRID)),min(ymax,math.floor((y+h+7)/GRID))+1):blocked.add((i,j))
  blocked.discard(st);blocked.discard(en)
  # constrain within service participant for sequence flows; allow message across white-box pools but avoid lane headers.
  heap=[];counter=itertools.count();dist={};prev={};start=(st[0],st[1],-1);dist[start]=0;heapq.heappush(heap,(abs(st[0]-en[0])+abs(st[1]-en[1]),next(counter),start));goal=None
  while heap:
   _,_,s=heapq.heappop(heap);x,y,d=s;g=dist[s]
   if (x,y)==en:goal=s;break
   for i,(dx,dy) in enumerate([(1,0),(-1,0),(0,1),(0,-1)]):
    q=(x+dx,y+dy)
    if not (xmin<=q[0]<=xmax and ymin<=q[1]<=ymax) or q in blocked:continue
    ns=(q[0],q[1],i);cost=g+1+(3 if d!=-1 and d!=i else 0)+min(occ[q],4)*(.9 if ismsg else 2)
    if cost<dist.get(ns,float('inf')):
     dist[ns]=cost;prev[ns]=s;h=abs(q[0]-en[0])+abs(q[1]-en[1]);heapq.heappush(heap,(cost+h,next(counter),ns))
  if goal is None:
   raise RuntimeError(f'No path {m.id} {a}->{b} {sa}/{sb} {st}/{en}')
  path=[];s=goal
  while True:
   path.append((s[0],s[1]));occ[(s[0],s[1])]+=1
   if s==start:break
   s=prev[s]
  path.reverse();path=[(x*GRID,y*GRID) for x,y in path]
  # exact port-to-grid via orthogonal joins
  q0snap=path[0];q1snap=path[-1];pts=[p0,q0,(q0snap[0],q0[1]),*path,(q1snap[0],q1[1]),q1,p1]
  out=[]
  for pt in pts:
   if out and pt==out[-1]:continue
   if len(out)>=2 and ((out[-2][0]==out[-1][0]==pt[0]) or (out[-2][1]==out[-1][1]==pt[1])):out[-1]=pt
   else:out.append(pt)
  return out
 def collides(box,others):x,y,w,h=box;return any(x<a+c+3 and x+w>a-3 and y<b+d+3 and y+h>b-3 for a,b,c,d in others)
 def flowlabel(pts,lab):
  if not lab:return None
  lines=label_lines(lab,30);w=max(65,max(map(len,lines))*7+10);h=15*len(lines)+4
  segs=sorted(zip(pts,pts[1:]),key=lambda ab:abs(ab[0][0]-ab[1][0])+abs(ab[0][1]-ab[1][1]),reverse=True)
  for p,q in segs:
   for t in [.5,.35,.65,.2,.8]:
    x=p[0]+(q[0]-p[0])*t;y=p[1]+(q[1]-p[1])*t
    candidates=[(x-w/2,y-h-5,w,h),(x-w/2,y+5,w,h)] if p[1]==q[1] else [(x+8,y-h/2,w,h),(x-w-8,y-h/2,w,h)]
    for z in candidates:
     if z[0]>90 and z[0]+w<width-25 and z[1]>TOP-25 and z[1]+h<diagramH-20 and not collides(z,list(obstacles.values())+label_used):label_used.append(z);return z
  # Fallback: label centered on longest segment; report label overlap as visual check.
  p,q=segs[0];z=((p[0]+q[0])/2-w/2,(p[1]+q[1])/2-h-5,w,h);label_used.append(z);return z
 for ismsg,flows in [(False,m.seq),(True,m.msg)]:
  for i,(a,b,lab) in enumerate(flows):
   pts=route(a,b,ismsg,i);lbl=flowlabel(pts,lab);fid=pref+(f'MessageFlow_{i}' if ismsg else f'Flow_{i}');ed=el(plane,'bpmndi:BPMNEdge',id=fid+'_di',bpmnElement=fid)
   for x,y in pts:el(ed,'di:waypoint',x=x,y=y)
   if lbl:el(el(ed,'bpmndi:BPMNLabel'),'dc:Bounds',**dict(zip(('x','y','width','height'),lbl)))
   edgecoords.append((ismsg,pts,lab,lbl))
 # SVG export drawn from the same DI geometry, not a bpmn.io export.
 note_lines=[]
 for note in m.notes:note_lines.extend(textwrap.wrap(note, int((width-90)/8)))
 height=diagramH+30+len(note_lines)*19
 svg=E.Element('{'+S+'}svg',nsmap={None:S},width=str(width),height=str(height),viewBox=f'0 0 {width} {height}')
 defs=se(svg,'defs');mk=se(defs,'marker',id='seq',viewBox='0 0 10 10',refX=9,refY=5,markerWidth=8,markerHeight=8,orient='auto');se(mk,'path',d='M0 0 L10 5 L0 10 Z',fill='#334155');mk=se(defs,'marker',id='msg',viewBox='0 0 10 10',refX=9,refY=5,markerWidth=9,markerHeight=9,orient='auto');se(mk,'path',d='M0 0 L10 5 L0 10 Z',fill='white',stroke='#176b87',stroke_width=1);mk=se(defs,'marker',id='msgstart',viewBox='0 0 10 10',refX=5,refY=5,markerWidth=7,markerHeight=7,orient='auto');se(mk,'circle',cx=5,cy=5,r=4,fill='white',stroke='#176b87',stroke_width=1)
 se(svg,'rect',width=width,height=height,fill='#fff')
 def txt(parent,x,y,lines,size=14,bold=False,anchor='middle',color='#172b4d'):
  t=se(parent,'text',x=x,y=y,text_anchor=anchor,font_family='DejaVu Sans, Arial, sans-serif',font_size=size,font_weight='600' if bold else '400',fill=color)
  for i,line in enumerate(lines):se(t,'tspan',x=x,dy=0 if i==0 else size+3).text=line
  return t
 txt(svg,30,34,[m.title],size=25,bold=True,anchor='start');txt(svg,30,59,['MedRestore • P00.04 | Non-executable BPMN collaboration • solid = sequence, dashed = message (REST / RabbitMQ)'],size=13,anchor='start',color='#475569')
 for p in m.pools:
  x,y,w,h=pbox[p['id']];se(svg,'rect',x=x,y=y,width=w,height=h,fill='#f8fafc' if p['rows'] else '#eef2f7',stroke='#475569',stroke_width=1.4)
  if p['rows']:
   se(svg,'rect',x=x,y=y,width=30,height=h,fill='#e4edf7',stroke='#475569',stroke_width=1);lx,ly,lw,lh=lanes[p['id']];se(svg,'rect',x=lx,y=ly,width=30,height=lh,fill='#f1f5f9',stroke='#64748b',stroke_width=1);g=se(svg,'g',transform=f'translate({x+19},{y+h/2}) rotate(-90)');txt(g,0,0,[p['name']],size=14,bold=True);g=se(svg,'g',transform=f'translate({lx+18},{ly+lh/2}) rotate(-90)');txt(g,0,0,[p['name']+' — responsibility'],size=10,color='#475569')
  else:txt(svg,x+18,y+35,[p['name']+'  (black-box participant)'],size=15,bold=True,anchor='start')
 for ismsg,pts,lab,lbl in edgecoords:
  at={'points':' '.join(f'{x:g},{y:g}' for x,y in pts),'fill':'none','stroke':'#176b87' if ismsg else '#334155','stroke_width':1.7 if ismsg else 1.8,'stroke_linejoin':'round','marker_end':'url(#msg)' if ismsg else 'url(#seq)'}
  if ismsg:at.update(stroke_dasharray='7 5',marker_start='url(#msgstart)')
  se(svg,'polyline',**at)
 for a,v in m.nodes.items():
  x,y,w,h=bounds[a];cx=x+w/2;cy=y+h/2;k=v['kind'];
  if k=='task':
   se(svg,'rect',x=x,y=y,width=w,height=h,rx=10,fill='#fff',stroke='#334155',stroke_width=1.8);lines=label_lines(v['label'],23);size=13 if len(lines)<=4 else 12;txt(svg,cx,cy-(len(lines)-1)*(size+3)/2+4,lines,size=size); # simple cog marker
   cxg=x+12;cyg=y+12;gp=[]
   for j in range(32):
    ang=2*math.pi*j/32;rr=5.8 if j%4 in (1,2) else 4.2;gp.append((cxg+rr*math.cos(ang),cyg+rr*math.sin(ang)))
   se(svg,'polygon',points=' '.join(f'{xx:.2f},{yy:.2f}' for xx,yy in gp),fill='none',stroke='#64748b',stroke_width=1);se(svg,'circle',cx=cxg,cy=cyg,r=1.8,fill='none',stroke='#64748b',stroke_width=1)
  elif k=='xor':
   se(svg,'polygon',points=f'{cx},{y} {x+w},{cy} {cx},{y+h} {x},{cy}',fill='#fff4dc',stroke='#92400e',stroke_width=1.7);se(svg,'path',d=f'M{cx-8} {cy-8} L{cx+8} {cy+8} M{cx+8} {cy-8} L{cx-8} {cy+8}',stroke='#92400e',stroke_width=3,fill='none')
  else:
   se(svg,'circle',cx=cx,cy=cy,r=19,fill='#fff',stroke='#334155',stroke_width=4 if k=='end' else 1.8)
   if k=='ms' or (k=='end' and mout[a]):
    fill='#334155' if k=='end' else '#fff';se(svg,'rect',x=cx-10,y=cy-7,width=20,height=14,fill=fill,stroke='#334155',stroke_width=1.3);se(svg,'path',d=f'M{cx-10} {cy-7} L{cx} {cy+1} L{cx+10} {cy-7}',fill='none',stroke='#fff' if k=='end' else '#334155',stroke_width=1.3)
   if k=='timer':se(svg,'circle',cx=cx,cy=cy,r=12,fill='none',stroke='#334155',stroke_width=1.4);se(svg,'path',d=f'M{cx} {cy-9} V{cy} L{cx+7} {cy+5}',stroke='#334155',stroke_width=1.6,fill='none')
  if a in labels:
   xx,yy,ww,hh=labels[a];txt(svg,xx+ww/2,yy+13,label_lines(v['label'],24),size=12,bold=k=='xor')
 for ismsg,pts,lab,lbl in edgecoords:
  if lbl:
   x,y,w,h=lbl;se(svg,'rect',x=x,y=y,width=w,height=h,rx=3,fill='#fff',fill_opacity=.94);txt(svg,x+w/2,y+13,label_lines(lab,30),size=12,color='#176b87' if ismsg else '#475569')
 if note_lines:
  se(svg,'rect',x=30,y=diagramH-15,width=width-60,height=height-diagramH-4+15,rx=5,fill='#f1f5f9',stroke='#cbd5e1');txt(svg,44,diagramH+5,['Design notes • approved baseline / open clarifications'],size=14,bold=True,anchor='start');txt(svg,44,diagramH+25,note_lines,size=13,anchor='start')
 dest=BASE/'sources/bpmn'/f'{m.id}.bpmn';dest.write_bytes(E.tostring(root,encoding='UTF-8',xml_declaration=True,pretty_print=True))
 out=BASE/'diagrams/bpmn'/f'{m.id}.svg';out.write_bytes(E.tostring(svg,encoding='UTF-8',xml_declaration=True,pretty_print=True));cairosvg.svg2png(url=str(out),write_to=str(out.with_suffix('.png')))
 return dict(id=m.id,pools=len(m.pools),expanded=sum(bool(p['rows']) for p in m.pools),nodes=len(m.nodes),sequence=len(m.seq),messages=len(m.msg),timers=sum(v['kind']=='timer' for v in m.nodes.values()),width=width,height=height)
if __name__=='__main__':
 for m in M:
  print(json.dumps(build(m)),flush=True)
