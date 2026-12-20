"""P00.08 targeted schema tests; no HTTP, broker, database or worker execution."""
import copy,json,yaml
from pathlib import Path
from jsonschema import Draft202012Validator,Draft7Validator,FormatChecker
C=Path(__file__).resolve().parent
fc=FormatChecker(); results=[]
def test(name,schema,value,expected,cls=Draft202012Validator):
 actual=cls(schema,format_checker=fc).is_valid(value)
 assert actual==expected,(name,actual,expected)
 results.append(dict(test=name,expected=expected,passed=True))
a=yaml.safe_load((C/'openapi/asset-service.yaml').read_text()); ar=a['components']['schemas']['AssetResponse']; ex=a['paths']['/api/assets']['post']['responses']['201']['content']['application/json']['example'];
test('persistent original valid',ar,ex,True)
test('temporary requires expiry',ar,dict(ex,storageMode='TEMPORARY'),False)
test('temporary with expiry',ar,dict(ex,storageMode='TEMPORARY',expiresAt='2026-12-08T10:00:00Z'),True)
test('persistent expiry prohibited',ar,dict(ex,expiresAt='2026-12-08T10:00:00Z'),False)
test('original cannot have result lineage',ar,dict(ex,jobId=ex['id']),False)
test('restored accepts model dimensions',ar,dict(ex,type='RESTORED',jobId=ex['id'],sourceAssetId=ex['id'],contentType='image/png',width=224,height=224),True)
test('restored must be png',ar,dict(ex,type='RESTORED',jobId=ex['id'],sourceAssetId=ex['id'],contentType='image/jpeg'),False)
r=yaml.safe_load((C/'openapi/restoration-service.yaml').read_text()); js=copy.deepcopy(r['components']['schemas']['JobResponse']);js['properties']['model']=r['components']['schemas']['ModelRef']; j=r['paths']['/api/restorations/{jobId}']['get']['responses']['200']['content']['application/json']['example'];
test('completed valid',js,j,True)
test('completed cannot have failure',js,dict(j,failureReason='INVALID_IMAGE'),False)
test('completed must have result',js,dict(j,resultAssetId=None),False)
test('completed cannot retry',js,dict(j,retryEligible=True),False)
f=dict(j,status='FAILED',resultAssetId=None,inferenceDurationMs=None,resultAvailable=False,failureReason='PROCESSING_TIMEOUT',retryEligible=True)
test('failed transient can retry',js,f,True)
test('failed permanent cannot retry',js,dict(f,failureReason='INVALID_IMAGE'),False)
test('failed cannot have result',js,dict(f,resultAssetId=j['resultAssetId']),False)
test('failed missing source cannot retry',js,dict(f,sourceAvailable=False),False)
p=dict(f,status='PENDING',completedAt=None,failureReason=None,retryEligible=False)
test('pending valid',js,p,True)
test('pending cannot have result duration',js,dict(p,inferenceDurationMs=1),False)
for name,good,bad in [('asset-deleted','USER_REQUESTED','RETENTION_EXPIRED'),('asset-expired','RETENTION_EXPIRED','SOURCE_DELETED')]:
 s=json.loads((C/'schemas'/f'{name}.schema.json').read_text());e=dict(assetId=ex['id'],reason=good,deletedAt='2026-12-07T10:00:00Z');test(name+' valid reason',s,e,True,Draft7Validator);test(name+' wrong reason',s,dict(e,reason=bad),False,Draft7Validator)
pd=a['components']['schemas']['ProblemDetails']; e=a['paths']['/api/assets']['post']['responses']['500']['content']['application/problem+json']['example'];test('canonical HTTP code',pd,e,True);test('unknown HTTP code',pd,dict(e,code='UNKNOWN_CODE'),False)
print(json.dumps(dict(tests=results,passed=len(results),runtime='NOT RUN'),indent=2))
