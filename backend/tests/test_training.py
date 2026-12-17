import pandas as pd
from ml.train import train

def test_training_exports_artifact_and_metrics(tmp_path):
    rows = []
    for index in range(20):
        fraud = index % 2
        rows.append({'title': f"{'urgent fee job' if fraud else 'software engineer role'} {index}", 'description': f"{'pay registration fee immediately' if fraud else 'technical interview and salary details'} {index}", 'fraudulent': fraud})
    csv = tmp_path / 'jobs.csv'; pd.DataFrame(rows).to_csv(csv, index=False)
    metrics = train(csv, tmp_path / 'artifacts')
    assert (tmp_path / 'artifacts' / 'fraud_classifier.joblib').exists()
    assert (tmp_path / 'artifacts' / 'metrics.json').exists()
    assert 0 <= metrics['pr_auc'] <= 1
    assert metrics['split']['overlap']==0
    assert sum(b['count'] for b in metrics['reliability'])==4
    for row in metrics['thresholds']:
        assert sum(row[k] for k in ['tn','fp','fn','tp'])==4


def test_normalization_conflicts_and_duplicates(tmp_path):
    from ml.train import split_frame, load_frame
    rows = [dict(title='Position '+str(i),fraud=i%2) for i in range(40)]
    rows.extend([dict(title='  ＰＯＳＩＴＩＯＮ   1 ',fraud=1),dict(title='POSITION 2',fraud=1)])
    path=tmp_path/'postings.csv'
    pd.DataFrame(rows).to_csv(path,index=False)
    training, test, stats = split_frame(load_frame(path))
    assert stats['duplicates_removed']==1 and stats['conflicting_rows']==2
    assert stats['overlap']==0 and len(training)+len(test)==39
    assert not (set(training['__text']) & set(test['__text']))
    assert 'Position 2' not in set(training['__text'])|set(test['__text'])


def test_mismatched_metadata_is_unavailable(tmp_path,monkeypatch):
    from app.services import classifier
    model = tmp_path/'model'
    model.write_bytes(b'not an artifact')
    report=tmp_path/'metrics.json'
    report.write_text('{"model_version":"test","artifact_sha256":"different"}')
    monkeypatch.setenv('HIREGUARD_MODEL_PATH',str(model))
    monkeypatch.setenv('HIREGUARD_METRICS_PATH',str(report))
    assert classifier.metrics()['status']=='unavailable'
    assert classifier.predict('synthetic')['score'] is None
