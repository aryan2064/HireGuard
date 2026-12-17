"""Evaluate the local decision policy on unseen exact texts. Only aggregate counts leave memory."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from train import load_frame, split_frame, diagnostics, sha256

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.services.investigation import analyze, VERSION
from app.services.classifier import _artifact, metrics


def messages(root):
    # Regression cases have expected signals, not population fraud labels.
    checks = {1:None, 2:'payment_request', 3:'identity_request', 4:'cheque_forwarding',
              5:'payment_request', 6:None, 7:'equipment_purchase', 8:'credential_request',
              9:'salary', 10:None, 11:'payment_request', 12:None}
    results = []
    for number, expected in checks.items():
        folder, = root.glob(f'{number:02}_*')
        original = (folder/'recruiter_message.txt').read_text(encoding='utf-8')
        attachments = [dict(id=p.stem, content=p.read_text(encoding='utf-8'), source_type='text')
                       for p in sorted(folder.glob('*.txt')) if p.stem!='recruiter_message'
                       and not p.stem.endswith(('notes','details'))]
        message, full = analyze(original), analyze(original,attachments)
        signals = {f['category'] for f in full['findings']}
        signals.update(c['field'] for c in full['consistency']['conflicts'])
        results.append(dict(case=number, expected=expected or 'no warning',
                            passed=expected in signals if expected else not signals,
                            message_ml=message['detectors']['ml_classifier']['score'],
                            message_risk=message['risk_score'], full_risk=full['risk_score']))
    return results


def evaluate(path):
    frame = load_frame(path)
    _, test, split = split_frame(frame)
    meta = metrics()['metrics']
    if (_artifact() is None or not meta or meta.get('dataset_sha256')!=sha256(path)
            or meta.get('split')!=split):
        raise ValueError('The dataset and grouped model metadata must match')
    risk = []
    for text in test['__text']:
        result = analyze(text)
        if result['detectors']['ml_classifier']['status']!='available':
            raise RuntimeError('Incomplete model predictions')
        risk.append(result['risk_score']/100)
    return dict(policy=VERSION, classifier=meta['model_version'], artifact_sha256=meta['artifact_sha256'],
                held_out=len(test), thresholds=diagnostics(test['__label'], np.array(risk))['thresholds'],
                synthetic=messages(Path(__file__).resolve().parents[1]/'test'))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--csv', type=Path, default=Path('ml/datasets/fake_job_postings.csv'))
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    output = json.dumps(evaluate(args.csv),indent=2,allow_nan=False)
    if args.output:
        args.output.write_text(output,encoding='utf-8')
    print(output)
