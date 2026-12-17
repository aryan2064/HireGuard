from ml.evaluate_recruitment import afri_group, distinct_templates, normalize, summarize


def test_real_source_filters():
    source = dict(category='Employment fraud',record_origin='real_world',
                  source_type='firsthand_sms',fraud_status='verified_fraudulent_request')
    assert afri_group(source)=='afri_verified'
    assert afri_group(dict(source,fraud_status='suspected_fraud'))=='afri_suspected'
    for update in [dict(category='Financial fraud'),dict(record_origin='synthetic'),
                   dict(source_type='synthetic_generated'),dict(fraud_status='unassessed')]:
        assert afri_group({**source,**update}) is None


def test_template_sensitivity():
    assert normalize('  Ｔest\nJob ') == 'test job'
    assert distinct_templates(['one example','one example','different scenario']) == [0,2]


def test_review_rates_keep_classifier_and_rules_separate():
    rows=[dict(source='test',channel='sms',categories=set(),classifier=24.99,policy=24.99),
          dict(source='test',channel='sms',categories={'payment_request'},classifier=50,policy=78)]
    result=summarize(rows)
    assert result['classifier']['flagged']=={'25':1,'50':1,'75':0}
    assert result['policy']['flagged']=={'25':1,'50':1,'75':1}
    assert result['no_findings']==1
