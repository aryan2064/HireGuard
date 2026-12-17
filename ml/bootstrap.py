"""Build the posting classifier from the pinned public EMSCAD mirror."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json

import httpx

from train import train

URL = 'https://www.kaggle.com/api/v1/datasets/download/shivamb/real-or-fake-fake-jobposting-prediction'
DIGEST = '59253295129d8b6a27607f9904f7d4ddf4dbb0ee35e079c7eb51b58b5e62bf60'
ARTIFACTS = Path('ml/artifacts')


def download(path):
    archive = BytesIO()
    with httpx.stream('GET', URL, follow_redirects=True, timeout=90) as response:
        response.raise_for_status()
        for chunk in response.iter_bytes(65536):
            if archive.tell() + len(chunk) > 20_000_000:
                raise ValueError('Unexpected EMSCAD archive size')
            archive.write(chunk)
    with ZipFile(archive) as source:
        info = source.getinfo('fake_job_postings.csv')
        if info.file_size != 50_061_601:
            raise ValueError('Unexpected EMSCAD release')
        data = source.read(info)
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError('EMSCAD checksum mismatch')
    path.write_bytes(data)


def main():
    weights = ARTIFACTS / 'fraud_classifier.joblib'
    if weights.exists():
        report = json.loads((ARTIFACTS / 'metrics.json').read_text())
        if sha256(weights.read_bytes()).hexdigest() != report['artifact_sha256']:
            raise ValueError('Local classifier does not match metrics.json')
        return
    from check_investigations import evaluate
    with TemporaryDirectory() as temp:
        path = Path(temp) / 'fake_job_postings.csv'
        print('Downloading and checking EMSCAD', flush=True)
        download(path)
        print('Training on the grouped development split', flush=True)
        train(path, ARTIFACTS)
        print('Evaluating the held-out split and synthetic scenarios', flush=True)
        result = evaluate(path)
        (ARTIFACTS / 'policy.json').write_text(
            json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')


if __name__ == '__main__':
    main()
