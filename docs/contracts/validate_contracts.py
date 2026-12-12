from pathlib import Path
import re,json,yaml,copy,collections
from jsonschema import Draft202012Validator,Draft7Validator,FormatChecker
C=Path(__file__).resolve().parent
D=C.parent
FC=FormatChecker()
def deref(obj,doc,base):
 if isinstance(obj,list):return [deref(x,doc,base) for x in obj]
 if not isinstance(obj,dict):return obj
 if '$ref' in obj:
  s=obj['$ref']; file,_,frag=s.partition('#'); target=doc if not file else json.loads((base/file).read_text()); item=target
  if frag:
   for k in frag.lstrip('/').split('/'):item=item[k.replace('~1','/').replace('~0','~')]
  return deref(item,target,base if not file else (base/file).parent)
 return {k:deref(v,doc,base) for k,v in obj.items()}
def walk(x):
 if isinstance(x,dict):
  yield x
  for v in x.values():yield from walk(v)
 elif isinstance(x,list):
  for v in x:yield from walk(v)
def check(s,x,cls):
 cls.check_schema(s); cls(s,format_checker=FC).validate(x)
def run():
 rest=(D/'design/sprint-02/catalogues/REST-API-CATALOGUE.md').read_text(); ev=(D/'design/sprint-02/catalogues/EVENT-CATALOGUE.md').read_text()
 expected=set(re.findall(r'^\| (GET|POST|PATCH|DELETE) (/[^ |]+)',rest,re.M)); expected_events=set(re.findall(r'^\| \w+ / ([a-z]+\.[a-z]+) \|',ev,re.M))
 actual=set(); ids=set(); examples=0; schemas=0; counts={}; public=private=0; negative=0
 for f in sorted((C/'openapi').glob('*.yaml')):
  d=yaml.safe_load(f.read_text()); assert d['openapi']=='3.1.0'; counts[f.stem]=0
  for n,s in d['components']['schemas'].items():Draft202012Validator.check_schema(deref(s,d,f.parent)); schemas+=1
  for n in walk(d):
   if '$ref' in n:deref(n,d,f.parent)
  for p,ops in d['paths'].items():
   for m,o in ops.items():
    key=(m.upper(),p); assert key not in actual; actual.add(key); counts[f.stem]+=1
    assert o['operationId'] not in ids; ids.add(o['operationId']); assert o['responses']; assert any(k.startswith('2') for k in o['responses'])
    assert set(re.findall(r'\{(\w+)\}',p))=={v['name'] for v in o.get('parameters',[]) if v['in']=='path' and v['required']}
    for req in o['security']:assert set(req)<=set(d['components']['securitySchemes'])
    if p.startswith('/api/'):
     public+=1; assert o['x-visibility']=='public'
     if p not in ['/api/auth/register','/api/auth/login','/api/auth/refresh']:assert any('bearerAuth' in r for r in o['security'])
    else:
     private+=1; assert o['x-visibility']=='private' and o['servers'][0]['url'].startswith('http://')
     if p!='/health':assert any('serviceToken' in r for r in o['security'])
    if p=='/internal/auth/session/validate':assert o['security']==[{'bearerAuth':[],'serviceToken':[]}]
    if p=='/api/auth/refresh':assert set(o['security'][0])=={'refreshCookie','csrfCookie','csrfHeader'}
    if p=='/api/auth/logout':assert set(o['security'][0])=={'bearerAuth','csrfCookie','csrfHeader'}
    for media in [o.get('requestBody',{}).get('content',{})]+[r.get('content',{}) for r in o['responses'].values()]:
     for entry in media.values():
      s=deref(entry['schema'],d,f.parent); Draft202012Validator.check_schema(s)
      if 'example' in entry:check(s,entry['example'],Draft202012Validator); examples+=1
    for status,r in o['responses'].items():
     if int(status)>=400 and p!='/health':
      e=r['content']['application/problem+json']['example']; assert e['status']==int(status) and e['code'] in r['x-error-codes']
      if status=='429':assert 'Retry-After' in r['headers']
     if status=='204':assert 'content' not in r
  # reject invalid representative requests
  def reject(name,value):
   nonlocal negative
   s=deref(d['components']['schemas'][name],d,f.parent); assert not Draft202012Validator(s,format_checker=FC).is_valid(value); negative+=1
  if f.stem=='identity-service':
   reject('RegisterRequest',{'email':'bad','password':'short','fullName':'x'}); reject('UpdateRolesRequest',{'roles':[]}); reject('UpdateRolesRequest',{'roles':['ROLE_USER','ROLE_USER']}); reject('LoginRequest',{'email':'a@example.com','password':'x','unexpected':True})
  if f.stem=='asset-service':reject('UploadRequest',{'file':'x','storageMode':'FOREVER'}); reject('ResultRequest',{'file':'x','sourceAssetId':'invalid','jobId':'invalid','attemptNumber':4})
  if f.stem=='restoration-service':
   u='11111111-1111-4111-8111-111111111111'; reject('RestoreRequest',{'sourceAssetId':u,'mode':'MANUAL'}); reject('RestoreRequest',{'sourceAssetId':u,'mode':'AUTOMATIC','model':'DNCNN'}); reject('RestoreRequest',{'sourceAssetId':u,'mode':'MANUAL','model':'OTHER'})
 assert actual==expected and len(actual)==28 and (public,private)==(20,8)
 a=yaml.safe_load((C/'asyncapi/medrestore-events.yaml').read_text()); assert a['asyncapi']=='3.0.0'; assert {v['address'] for v in a['channels'].values()}==expected_events; assert len(a['operations'])==16
 for n in walk(a):
  if '$ref' in n:deref(n,a,C/'asyncapi')
 for name,msg in a['components']['messages'].items():
  s=deref(msg['payload'],a,C/'asyncapi'); Draft7Validator.check_schema(s); assert a['channels'][name]['x-bound-queue']==msg['x-queue']
  assert a['operations']['send'+name]['x-service']==msg['x-producer']; assert a['operations']['receive'+name]['x-service']==msg['x-consumer']
  for e in msg['examples']:
   value=e['payload']; check(s,value,Draft7Validator); examples+=1
   for invalid in [dict(value,schemaVersion=2),dict(value,unexpected=True),dict(value,payload=dict(value['payload'],unexpected=True)),dict(value,eventId='not-uuid')]:assert not Draft7Validator(s,format_checker=FC).is_valid(invalid); negative+=1
   if 'attemptNumber' in value['payload']:
    invalid=dict(value,payload=dict(value['payload'],attemptNumber=4)); assert not Draft7Validator(s,format_checker=FC).is_valid(invalid); negative+=1
 for f in (C/'schemas').glob('*.schema.json'):Draft7Validator.check_schema(json.loads(f.read_text()))
 assert len(list((C/'schemas').glob('*.schema.json')))==9
 return dict(rest_operations=len(actual),public=public,private=private,service_counts=counts,openapi_component_schemas=schemas,asyncapi_messages=len(a['components']['messages']),asyncapi_operations=len(a['operations']),json_schema_files=9,positive_examples=examples,negative_examples=negative,local_reference_resolution='passed',official_openapi_validator='not run',official_asyncapi_validator='not run',runtime='not run')
if __name__=='__main__':print(json.dumps(run(),indent=2))
