"""All files in test/ are synthetic. Exercise local rules even without ML weights."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_session
from app.main import app
from app.services import investigation as policy


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(policy, 'predict', lambda text:dict(status='unavailable',score=None,model_version=None))


@pytest.fixture(scope='module', params=['generated'] + (
    ['local'] if any((Path(__file__).resolve().parents[2]/'test').glob('[0-9][0-9]_*')) else []
))
def packet_root(tmp_path_factory, request):
    if request.param == 'local':
        return Path(__file__).resolve().parents[2]/'test'
    from demo.build_packets import generate
    root = tmp_path_factory.mktemp('synthetic')
    generate(root)
    return root


@pytest.mark.parametrize('case,expected', [
    (1, set()), (2, {'payment_request','urgency'}), (3, {'identity_request','domain_mismatch'}),
    (4, {'cheque_forwarding'}), (5, {'payment_request','identity_request'}), (6,set()),
    (7, {'equipment_purchase'}), (8, {'credential_request'}), (9,set()), (10,set()),
    (11,{'payment_request','urgency'}), (12,set()),
])
def test_synthetic_cases(case,expected,packet_root):
    root=next(packet_root.glob(f'{case:02}_*'))
    first=(root/'recruiter_message.txt').read_text(encoding='utf-8')
    extra=[dict(id=p.stem,source_type='text',content=p.read_text(encoding='utf-8'))
           for p in sorted(root.glob('*.txt')) if p.stem!='recruiter_message'
           and not p.stem.endswith(('notes','details'))]
    result=policy.analyze(first,extra)
    assert {'offer_letter','selection_email','job_description','compensation_schedule',
            'joining_checklist','acceptance_form'} <= {s['id'] for s in extra}
    assert len(extra)<=12
    if case in (1,6,10,12):
        assert not result['consistency']['conflicts']
    categories={f['category'] for f in result['findings']}
    if expected:
        assert expected<=categories
        assert result['risk_score']>=75
    else:
        assert not categories
    if case==9:
        assert [c['field'] for c in result['consistency']['conflicts']]==['salary']
    texts={'original':first,**{s['id']:s['content'] for s in extra}}
    for f in result['findings']:
        assert texts[f['source_id']][f['start']:f['end']]==f['evidence']
    assert result['detectors']['ml_classifier']['score'] is None


@pytest.mark.parametrize('amount,conflict',[
    ('INR 60,000 per month',False),('INR 75,000 per month',False),
    ('INR 80,000 per month',True),('USD 60,000 per month',True),
    ('INR 48,000',True)])
def test_salary_range_comparison(amount,conflict):
    from app.services.consistency import compare
    sources=[dict(id=str(i),source_type='text',content='Salary: '+s)
             for i,s in enumerate(['INR 7,00,000–9,00,000 per year',amount])]
    assert bool(compare(sources)['conflicts'])==conflict


def test_no_cross_boundary_or_duplicate_scoring(monkeypatch):
    monkeypatch.setattr(policy,'predict',lambda text:dict(status='available', score=1, model_version='test'))
    def source(text):
        return dict(id='attachment',content=text,source_type='text')
    assert not policy.analyze('Please pay',[source('INR 500')])['findings']
    message='Please pay INR 500 for onboarding.'
    assert policy.analyze(message,[source(message)])['risk_score']==policy.analyze(message)['risk_score']==78
    assert not policy.analyze('We never charge a registration fee of INR 499.')['findings']
    assert not policy.analyze('Send your resume by 5 pm.')['findings']
    assert policy.analyze('Upload your PAN card before interview.')['risk_score']>=50


@pytest.fixture
def client():
    db=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(db)
    factory=sessionmaker(db)
    def session():
        with factory() as value:
            yield value
    app.dependency_overrides[get_session]=session
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        db.dispose()


def test_evidence_changes_and_reanalysis(client):
    payload={'title':'Synthetic','text':'Salary: INR 48000','sources':[
        {'source_type':'offer_letter','content':'Salary: INR 32000. Pay a registration fee of INR 500.'}]}
    record=client.post('/api/investigations',json=payload).json()
    path='/api/investigations/'+record['id']
    attachment=client.get(path+'/sources').json()[0]
    result=client.post(path+'/run').json()
    assert result['findings'][0]['source_id']==attachment['id']
    assert result['consistency']['status']=='available'
    assert client.delete('/api/sources/'+attachment['id']).status_code==204
    stale=client.get(path).json()
    assert stale['status']=='stale' and stale['risk_score'] is None
    assert stale['detectors']=={} and stale['findings']==[] and stale['entities']=={}
    assert client.get(path+'/export').status_code==409
    assert client.get('/api/intelligence/graph').json()['nodes']==[]
    assert client.post(path+'/evidence',json={**payload,'revision':result['revision']}).status_code==409
    assert client.post(path+'/run?revision='+str(record['revision'])).status_code==409
    rerun=client.post(path+'/run').json()
    assert rerun['risk_score']==0 and len(rerun['run_history'])==2
    assert rerun['evidence_version']==2
    assert client.post(path+'/sources',json={'content':'New evidence'}).status_code==201
    assert client.get(path).json()['risk_score'] is None


def test_previews_do_not_create_cases(client):
    url='/api/evidence/preview'
    assert client.post(url,files={'file':('test.txt',b'Test message','text/plain')}).json()['text']=='Test message'
    assert client.post(url,files={'file':('test.pdf',b'invalid','application/pdf')}).status_code==422
    assert client.post('/api/evidence/website',json={'url':'http://127.0.0.1'}).status_code==422
    assert client.get('/api/investigations').json()==[]

def test_edit_is_atomic_and_retains_versioned_summary(client):
    payload={'title':'Synthetic','text':'Message'}
    record=client.post('/api/investigations',json=payload).json()
    path='/api/investigations/'+record['id']
    result=client.post(path+'/run').json()
    change={**payload,'revision':result['revision'],'title':'Edited',
            'sources':[{'content':'Please send your bank account confirmation.'}]}
    assert client.post(path+'/evidence',json={**change,'remove':['missing']}).status_code==409
    assert client.get(path+'/sources').json()==[]
    assert client.get(path).json()['title']==record['title']
    saved=client.post(path+'/evidence',json=change).json()
    assert saved['title']=='Edited' and saved['status']=='stale'
    assert saved['run_history'][0]['score']==0
    assert client.post(path+'/evidence',json=change).status_code==409
    assert len(client.get(path+'/sources').json())==1


def test_preview_html_and_redirects(client,monkeypatch):
    import httpx
    from app.services import web_extract
    original=httpx.AsyncClient
    response={'status':200}
    def handler(request):
        assert request.url.host=='93.184.216.34'
        assert request.headers['host']=='example.test'
        return httpx.Response(response['status'],headers={'content-type':'text/html'},
                              stream=httpx.ByteStream(b'<p>Role</p><script>hidden</script>'))
    monkeypatch.setattr(web_extract,'_validate',lambda url:('example.test','93.184.216.34'))
    monkeypatch.setattr(httpx,'AsyncClient',lambda **kw:original(transport=httpx.MockTransport(handler),**kw))
    def preview():
        return client.post('/api/evidence/website',json={'url':'https://example.test'})
    assert preview().json()['text']=='Role'
    response['status']=302
    assert preview().status_code==422
    response['status']=200
    monkeypatch.setattr(web_extract,'MAX_BYTES',4)
    assert preview().status_code==422

def test_dashboard_archive_and_graph(client):
    prefix = '/api/investigations'
    def create(name, address):
        response = client.post(prefix, json={
            'title': 'Synthetic '+name, 'text': 'Contact '+address,
            'sources': [{'source_type':'text','content':'UPI ID: synthetic@bank'}]})
        assert response.status_code == 201
        return prefix+'/'+response.json()['id']
    a = create('A','one@example.test')
    b = create('B','two@example.test')
    draft = create('Draft','one@example.test')
    record = client.post(a+'/run').json()
    client.post(b+'/run').raise_for_status()
    rows = client.get('/api/cases').json()
    assert len(rows)==3 and all('text' not in row and 'entities' not in row for row in rows)
    assert next(r for r in rows if draft.endswith(r['id']))['risk_score'] is None
    graph = client.get('/api/intelligence/graph').json()
    assert [g['size'] for g in graph['clusters']]==[2]
    payment, = [n for n in graph['nodes'] if n['type']=='payment']
    assert payment['count']==2 and payment['label']=='synthetic@bank'
    scoped = client.get(a+'/graph').json()
    assert not any(n['label']=='two@example.test' for n in scoped['nodes'])
    assert any(e.get('identifier')==payment['id'] for e in scoped['edges'])
    payload = dict(archived=True,revision=record['revision'])
    assert client.post(a+'/archive',json={'archived':True}).status_code==422
    archived = client.post(a+'/archive',json=payload).json()
    assert archived['archived'] and archived['revision']>record['revision']
    assert client.post(a+'/archive',json=payload).status_code==409
    assert client.delete(a+'?revision='+str(record['revision'])).status_code==409
    assert client.get(a+'/graph').json()['nodes']==[]
    assert client.get('/api/intelligence/graph').json()['clusters']==[]
    assert client.get(b+'/semantic-similar').json()['status']=='insufficient_evidence'
    assert len(client.get(prefix).json())==2
    restored = client.post(a+'/archive',json=dict(archived=False,revision=archived['revision'])).json()
    assert not restored['archived'] and restored['risk_score']==record['risk_score']
    assert client.get(a).json()['run_history']==record['run_history']
    assert client.delete(a+'?revision='+str(restored['revision'])).status_code==204
    assert client.get(a).status_code==404


def test_offline_semantic_cache_and_attachments(monkeypatch):
    from types import SimpleNamespace
    from collections import OrderedDict
    from app.services import semantic
    monkeypatch.setattr(semantic,'_vectors',OrderedDict())
    records = [SimpleNamespace(id=i,title=str(i)) for i in range(2)]
    texts = {0:['alpha'],1:['beta']}
    def compare():
        return semantic.similar(records[0],records,texts=texts)
    monkeypatch.setattr(semantic,'_model',lambda:None)
    assert compare()['status']=='unavailable' and not compare()['matches']
    calls = []
    def encode(chunks, **kwargs):
        calls.append(chunks)
        return [[1.,0.] if s=='alpha' else [0.,1.] for s in chunks]
    monkeypatch.setattr(semantic,'_model',lambda:SimpleNamespace(encode=encode))
    assert compare()['matches'][0]['score']==0
    assert compare()['status']=='available' and len(calls)==2
    texts[1].append('alpha')
    assert compare()['matches'][0]['score']==pytest.approx(0.7071)
    assert len(calls)==3 and calls[-1]==['beta','alpha']

def test_markdown_quotes_untrusted_source(client):
    text = 'Synthetic\n```\n![example](https://example.test/image)'
    record = client.post('/api/investigations',json=dict(title='Synthetic', text=text)).json()
    path = '/api/investigations/'+record['id']
    client.post(path+'/run').raise_for_status()
    report = client.get(path+'/export').text
    assert '````text\n'+text+'\n````' in report
    assert '## Checks' in report and '## Analysis history' in report

def test_local_moderation(client):
    path='/api/reports'
    for status in ['approved','rejected']:
        item=client.post(path,json={'description':'Synthetic local report'}).json()
        assert client.get(path).json()==[]
        assert client.get('/api/moderation').json()==[item]
        url=path+'/'+item['id']
        assert client.post(url+'/decision',json={'status':'pending'}).status_code==422
        assert client.post(url+'/decision',json={'status':status}).status_code==200
        assert client.post(url+'/decision',json={'status':status}).status_code==409
        assert client.get('/api/moderation').json()==[]
        assert bool(client.get(path).json())==(status=='approved')
        assert bool(client.get('/api/moderation?status=rejected').json())==(status=='rejected')
        assert client.delete(url).status_code==204
        assert client.delete(url).status_code==404


def test_privacy_controls(client):
    path='/api/reports'
    assert client.get(path).headers['cache-control']=='no-store'
    assert client.get(path,headers={'host':'untrusted.example'}).status_code==400
    assert client.post(path,headers={'origin':'https://untrusted.example'},
                       json={'description':'synthetic report'}).status_code==403
    invalid = client.post(path,json={'description':'private'})
    assert invalid.status_code==422 and 'private' not in invalid.text
    assert client.post(path,headers={'content-length':'12000000'},content=b'x').status_code==413
    assert client.get('/api/moderation').json()==[]


def test_nonpublic_website_and_mixed_resolution(monkeypatch):
    from app.services import web_extract
    for ips in (['127.0.0.1'],['::1'],['64:ff9b::7f00:1'],['1.1.1.1','10.0.0.1']):
        monkeypatch.setattr(web_extract.socket,'getaddrinfo',lambda *a,**kw:[(0,0,0,0,(ip,80)) for ip in ips])
        with pytest.raises(ValueError):
            web_extract._validate('https://synthetic.example/path')

def test_demo_never_persists(client):
    response=client.post('/api/demo',json={'title':'Synthetic demo','text':'Pay INR 499 for onboarding.',
                                          'sources':[{'source_type':'text','content':'Offer letter'}]})
    assert response.status_code==200 and response.json()['risk_score']>=75
    assert response.json()['findings'][0]['source_id']=='original'
    assert client.get('/api/cases').json()==[]
    assert client.get('/api/intelligence/graph').json()['nodes']==[]
