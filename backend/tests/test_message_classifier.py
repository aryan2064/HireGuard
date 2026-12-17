"""Synthetic unit fixtures, excluded from training and evaluation."""
import json
from hashlib import sha256
from pathlib import Path

from app.services import message_classifier as model
from ml.train_messages import clean, rates


def test_local_message_model_digest():
    folder = Path(__file__).resolve().parents[2] / 'ml' / 'message_model'
    weights = folder / 'weights.json'
    if not weights.exists():
        import pytest
        pytest.skip('Optional research weights are not distributed with the source')
    digest = sha256(weights.read_bytes()).hexdigest()
    for report in ('training.json', 'evaluation.json'):
        assert json.loads((folder / report).read_text())['weights_sha256'] == digest


def test_no_model_or_incompatible_schema(tmp_path):
    path = tmp_path / 'weights.json'
    assert model.predict('sample', path)['score'] is None
    path.write_text(json.dumps(dict(version=model.VERSION, schema='unknown')))
    assert model.predict('sample', path)['status'] == 'unavailable'


def test_concepts_and_prediction(tmp_path):
    text = 'Earn 500 per day from home. Contact us on WhatsApp.'
    bits = model.features(text)
    assert bits['channel_pitch'] == bits['earnings_pitch'] == 1
    assert model.features(text + ' https://example.org/interview') == bits
    weights = dict.fromkeys(bits, 0)
    weights['remote'] = 1
    path = tmp_path / 'weights.json'
    path.write_text(json.dumps(dict(version=model.VERSION, schema=model.SCHEMA,
                                    weights=weights, bias=0)))
    assert model.predict(text, path)['score'] == 73.11
    assert model.predict('  ', path)['score'] is None


def test_holdout_and_template_groups():
    reserved = 'Job opening for a quality analyst on the remote engineering team today'
    other = 'Please come to the office for a meeting with our design lead'
    conflict = 'An unrelated message with conflicting labels'
    rows, groups, counts = clean([
        (reserved + ' now', 1, 'a'),
        (other, 0, 'b'), (other + ' 123', 0, 'b'), (other + ' tomorrow', 0, 'b'),
        (conflict, 1, 'a'), (conflict, 0, 'b')
    ], [reserved])
    assert counts == dict(reserved_similar=1, duplicates=2, conflicts=1)
    assert len(rows) == 2 and len(set(groups)) == 1
    assert rates([24, 50, 75])['flagged'] == {'25': 2, '50': 2, '75': 1}
