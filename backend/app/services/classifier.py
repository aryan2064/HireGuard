"""Only pair local model weights with their corresponding evaluation metadata."""
import hashlib
import json
import math
import os
from pathlib import Path
from functools import lru_cache


@lru_cache(maxsize=1)
def _load(model_path, metrics_path):
    try:
        import joblib
        report = json.loads(metrics_path.read_text(encoding='utf-8'))
        with model_path.open('rb') as stream:
            digest = hashlib.file_digest(stream,'sha256').hexdigest()
            if report.get('artifact_sha256') != digest or not report.get('model_version'):
                return None, None
            stream.seek(0)
            model = joblib.load(stream)
        return model, report
    except Exception:
        return None, None


def _pair():
    model = Path(os.getenv('HIREGUARD_MODEL_PATH','ml/artifacts/fraud_classifier.joblib'))
    report = Path(os.getenv('HIREGUARD_METRICS_PATH','ml/artifacts/metrics.json'))
    return _load(model,report)


def _artifact():
    return _pair()[0]


def predict(text: str):
    model, report = _pair()
    if model is None:
        return {'status':'unavailable','score':None,'model_version':None}
    try:
        score = float(model.predict_proba([text])[0][1])
        if not math.isfinite(score) or not 0 <= score <= 1:
            raise ValueError('Invalid prediction')
        return {'status':'available','score':round(score*100,2),'model_version':report['model_version']}
    except Exception:
        return {'status':'error','score':None,'model_version':report['model_version']}


def metrics():
    _, report = _pair()
    if not report:
        return {'status':'unavailable','metrics':None}
    result = {'status':'available','metrics':report}
    path = Path(os.getenv('HIREGUARD_METRICS_PATH','ml/artifacts/metrics.json')).with_name('policy.json')
    if path.is_file():
        try:
            from .investigation import VERSION
            policy = json.loads(path.read_text(encoding='utf-8'))
            if policy.get('artifact_sha256') == report['artifact_sha256'] and policy.get('policy') == VERSION:
                result['policy'] = policy
        except (OSError, ValueError, AttributeError):
            pass
    return result
