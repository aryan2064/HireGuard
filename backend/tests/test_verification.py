from app.services.verification import verify

def test_domain_mismatch_is_observable():
    result = verify('Contact recruiter@acme-careers.test and visit https://acme-example.test/apply')
    names = {check['name'] for check in result['checks']}
    assert 'email_url_consistency' in names
    assert 'domain_distance' in names
