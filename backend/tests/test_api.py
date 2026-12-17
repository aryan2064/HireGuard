from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_session

def test_persistent_creation_and_validation(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path / "test.db"}', connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    def session():
        with factory() as value:
            yield value
    app.dependency_overrides[get_session] = session
    try:
        client = TestClient(app)
        response = client.post('/api/investigations', json={'title': 'Offer', 'text': 'Recruitment message'})
        assert response.status_code == 201
        record = response.json()
        assert record['risk_score'] is None
        assert record['coverage'] == 0
        assert client.get('/api/investigations/' + record['id']).json() == record
        assert len(client.get('/api/investigations').json()) == 1
        assert client.post('/api/investigations', json={'title': ' ', 'text': 'x'}).status_code == 422
        assert client.get('/api/investigations/missing').status_code == 404
        assert client.get('/api/health').json()['database'] == 'ready'
        analyzed = client.post('/api/investigations/' + record['id'] + '/run')
        assert analyzed.status_code == 200
        assert analyzed.json()['status'] == 'analyzed'
        assert analyzed.json()['risk_score'] is not None
        assert analyzed.json()['verification']['status'] == 'unavailable'
        assert analyzed.json()['detectors']['rules']['status'] == 'available'
        assert client.get('/api/investigations/' + record['id'] + '/findings').status_code == 200
        assert client.get('/api/investigations/' + record['id'] + '/detectors').json()['rules']['status'] == 'available'
        assert client.get('/api/models/metrics').status_code == 200
        assert client.get('/api/statistics').json()['analyzed'] == 1
        assert client.get('/api/detectors').json()['rules']['status'] == 'available'
        network = client.post('/api/investigations/' + record['id'] + '/network-verify')
        assert network.status_code == 200
        assert client.get('/api/investigations/' + record['id']).json()['verification']['network']['status'] in ('available', 'unavailable')
        assert client.get('/api/investigations/' + record['id'] + '/network-verify').status_code == 200
        source = client.post('/api/investigations/' + record['id'] + '/sources', json={'source_type': 'offer_letter', 'content': 'Role: Analyst. Salary: ₹18,000 per month'})
        assert source.status_code == 201
        assert len(client.get('/api/investigations/' + record['id'] + '/sources').json()) == 1
        source_id = source.json()['id']
        assert client.delete('/api/sources/' + source_id).status_code == 204
        assert client.get('/api/investigations/' + record['id'] + '/sources').json() == []
        client.post('/api/investigations/' + record['id'] + '/sources', json={'source_type': 'offer_letter', 'content': 'Role: Analyst. Salary: ₹18,000 per month'})
        consistency = client.post('/api/investigations/' + record['id'] + '/consistency')
        assert consistency.status_code == 200
        assert consistency.json()['status'] == 'available'
        assert consistency.json()['sources'][0]['source_id'] == 'original'
        client.post('/api/investigations/' + record['id'] + '/sources', json={'source_type': 'job_description', 'content': 'Role: Developer. Salary: ₹45,000 per month'})
        compared = client.post('/api/investigations/' + record['id'] + '/consistency').json()
        assert compared['status'] == 'available'
        assert any(item['field'] == 'salary' for item in compared['conflicts'])
        rerun = client.post('/api/investigations/' + record['id'] + '/run').json()
        assert rerun['consistency']['status'] == 'available'
        assert client.get('/api/investigations/' + record['id'] + '/consistency').json()['status'] == 'available'
        graph = client.get('/api/intelligence/graph')
        assert graph.status_code == 200
        assert graph.json()['stats']['investigations'] == 1
        assert client.get('/api/investigations/' + record['id'] + '/graph').status_code == 200
        assert client.get('/api/investigations/' + record['id'] + '/similar').json()['status'] == 'insufficient_evidence'
        assert client.get('/api/investigations/' + record['id'] + '/semantic-similar').status_code == 200
        rejected = client.post('/api/investigations/' + record['id'] + '/documents', files={'document': ('note.txt', b'hello', 'text/plain')})
        assert rejected.status_code == 415
        rejected_image = client.post('/api/investigations/' + record['id'] + '/screenshots', files={'screenshot': ('note.txt', b'hello', 'text/plain')})
        assert rejected_image.status_code == 422
        oversized = client.post('/api/investigations/' + record['id'] + '/documents', files={'document': ('large.pdf', b'%PDF' + b'x' * (10 * 1024 * 1024 + 1), 'application/pdf')})
        assert oversized.status_code == 422
        website = client.post('/api/investigations/' + record['id'] + '/website', params={'url': 'file:///etc/passwd'})
        assert website.status_code == 422
        loopback = client.post('/api/investigations/' + record['id'] + '/website', params={'url': 'http://127.0.0.1:8000/'})
        assert loopback.status_code == 422
        exported = client.get('/api/investigations/' + record['id'] + '/export')
        assert exported.status_code == 200
        assert exported.headers['content-type'].startswith('text/markdown')
        assert 'HireGuard investigation' in exported.text
        assert client.delete('/api/investigations/' + record['id']).status_code == 204
        assert client.get('/api/investigations/' + record['id']).status_code == 404
        report = client.post('/api/reports', json={'description': 'This is a synthetic report for testing moderation.'})
        assert report.status_code == 201
        assert report.json()['moderation_status'] == 'pending'
        assert client.get('/api/reports').json() == []
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
