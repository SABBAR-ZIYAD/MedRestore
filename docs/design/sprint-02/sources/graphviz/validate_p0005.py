"""Local design artifact checks; not UML metamodel or SQL/runtime validation.
Usage: python validate_p0005.py [path/to/sprint-02]
Requires Graphviz dot and Pillow.
"""
import sys, json, re, subprocess, tempfile, xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
s=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
manifest=json.loads((s/'sources/graphviz/P00.05-manifest.json').read_text())
assert len(manifest)==17 and len({i['name'] for i in manifest})==17
assert {k:sum(i['category']==k for i in manifest) for k in ('use-cases','classes','data-models','internal-architecture','communication')}=={'use-cases':5,'classes':4,'data-models':3,'internal-architecture':4,'communication':1}
checks=[]; tables=fields=0; usecases=0
with tempfile.TemporaryDirectory() as tmp:
 for i in manifest:
    p=s/i['source']; raw=p.read_text();
    # Parse and render from the source, ensure output matches shipped exports exactly in local Graphviz environment.
    for ext in ('svg','png'):
        out=Path(tmp)/('re-render.'+ext)
        r=subprocess.run(['dot','-T'+ext,str(p),'-o',str(out)],capture_output=True,check=True)
        assert not r.stderr.strip(),(p,r.stderr)
        assert out.read_bytes()==(s/i[ext]).read_bytes(),(p,ext,'render drift')
    xml=ET.parse(s/i['svg']); assert xml.getroot().tag.endswith('svg')
    nodes={g.find('{http://www.w3.org/2000/svg}title').text for g in xml.iter('{http://www.w3.org/2000/svg}g') if g.get('class')=='node'}
    assert nodes
    with Image.open(s/i['png']) as im: dims=im.size; im.verify()
    if i['category']=='use-cases':
        ids=set(re.findall(r'\b(?:UC|ID|AS|RS|IN)-\d{2}\b',raw)); ids.discard('UC-00')
        expected={'UC-00-global':23,'UC-01-identity':10,'UC-02-assets':12,'UC-03-restoration':12,'UC-04-inference':6}[i['name']]
        assert len(ids)==expected,(i['name'],ids); usecases+=expected
        assert 'cluster_' in raw
    if i['category']=='data-models':
        db=i['name'][3:]; text=(s/'catalogues/DATA-DICTIONARY.md').read_text().split(f'## {db}_db\n')[1].split('\n## ')[0]
        expected={k:[f.strip().split()[0].rstrip('?') for f in v.rstrip('.').split('|')] for k,v in re.findall(r'- \*\*(\w+)\*\*: ([^\n]+)',text)}
        assert nodes==set(expected)|{'legend'},(nodes,expected)
        cd=(s/'sources/graphviz'/('CD-'+db+'.dot')).read_text()
        for tab,cols in expected.items():
            line=next(l for l in raw.splitlines() if l.startswith(tab+' [shape=plain'))
            cl=next(l for l in cd.splitlines() if l.startswith(tab+' [shape=plain'))
            for col in cols:
                assert col+': ' in line,(tab,col)
                camel=re.sub(r'_([a-z])',lambda m:m.group(1).upper(),col)
                assert camel+': ' in cl,(tab,camel)
            assert len(re.findall(r'<TD ALIGN="LEFT">[a-z_]+: ',line))==len(cols)
            tables+=1;fields+=len(cols)
    checks.append({'diagram':i['name'],'nodes':len(nodes),'png_dimensions':dims,'dot_render':'PASS','svg_xml':'PASS','png_integrity':'PASS','source_export_byte_match':'PASS'})
assert tables==12 and usecases==63
raw=(s/'sources/graphviz/communication.dot').read_text()
keys=set(re.findall(r'\b(?:restoration|inference|asset)\.(?:requested|started|succeeded|failed|completed|deleted|expired)\b',raw.replace("\\n"," "))); assert len(keys)==8,keys
assert re.findall(r'\b(\w+) -> s3\b',raw)==['asset'] and not re.search(r'gateway -> inference',raw)
assert 'No persistent database or direct S3' in (s/'sources/graphviz/CD-inference.dot').read_text()
assert 'No database, JPA, direct S3, public API' in (s/'sources/graphviz/IA-inference.dot').read_text()
print(json.dumps({'diagrams':checks,'table_count':tables,'field_count':fields,'numbered_use_cases':usecases,'routing_keys':sorted(keys),'status':'PASS'},indent=2))
