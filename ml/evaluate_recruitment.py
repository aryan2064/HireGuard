"""External message evaluation. Never write individual texts, identifiers or predictions."""
import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
sys.path.insert(0, str(ROOT / 'ml'))
from train import load_frame, sha256
from app.services.classifier import metrics
from app.services.investigation import VERSION, analyze

DATA = ROOT / 'ml' / 'datasets'
SHIELD = 'rasheq/scam-shield-sms/resolve/596ea9aab799041e8629e77b22e43909c008bc36/'
FILES = {
    'shield_test.csv': (SHIELD+'test.csv','6cd0f4c8720e75f48ca3abbccd03237d33d9490665838c4dc8b6b81aafabd903'),
    'shield_val.csv': (SHIELD+'val.csv','87aa542c8bc1f487788c75821c18c2ca13c5751c5906e2891772d0d1b45c4af9'),
    'shield_train.csv': (SHIELD+'train.csv','d4e2600013d8d42539c31329484891d4c598fb4c5c2e648bfa7a7402d9240250'),
    'afriscam.jsonl': ('Afrieval/AfriScam/resolve/0d9415d77257f07b2c3717c37a131b558d3defe7/data/afriscam-v0.1.jsonl',
                       'f6e82cf2485314acb7113cc07915ada69957b97c14d0d33cfd739abf805aead8'),
    'recruiter_v1.csv': ('Cata-Risk-Lab/recruiter-harvesting-dataset-v1/resolve/5199e0e03005ac0a8e6a7da04bdc096538799b8b/recruiter_harvesting_v1.csv.txt',
                         '34ea3e462828d7603f4c66a565fb46230a9a1a870a9498014f137b8d9fc7aea6'),
}
CUTOFFS = (25, 50, 75)


def check_inputs(download):
    for name, (remote, digest) in FILES.items():
        path = DATA/name
        if download and not path.exists():
            import httpx
            body = bytearray()
            with httpx.stream('GET', 'https://huggingface.co/datasets/'+remote,
                              follow_redirects=True, timeout=60) as response:
                response.raise_for_status()
                for chunk in response.iter_bytes(chunk_size=65536):
                    if len(body)+len(chunk)>30_000_000:
                        raise ValueError('Published data exceeds the expected size')
                    body.extend(chunk)
            from hashlib import sha256 as hash_bytes
            if hash_bytes(body).hexdigest()!=digest:
                raise ValueError('Unexpected dataset digest for '+name)
            with path.open('xb') as stream:
                stream.write(body)
        if not path.is_file() or sha256(path)!=digest:
            raise ValueError('Missing or modified data file: '+name)


def normalize(text):
    return ' '.join(unicodedata.normalize('NFKC',text).casefold().split())


def afri_group(row):
    if row['category']!='Employment fraud' or row['record_origin']!='real_world':
        return None
    if row['source_type'] not in {'firsthand_whatsapp','firsthand_sms','firsthand_other',
                                   'public_screenshot_sms','public_screenshot_email'}:
        return None
    return {'verified_fraudulent_request':'afri_verified',
            'suspected_fraud':'afri_suspected'}.get(row['fraud_status'])


def messages():
    for part in ('test','val','train'):
        with (DATA/f'shield_{part}.csv').open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                if (row['origin'],row['label'],row['family'])==('real','scam','job_task'):
                    yield 'shield',row['text'],part,row['channel'],row['source']
    with (DATA/'afriscam.jsonl').open(encoding='utf-8') as f:
        for line in f:
            row = json.loads(line)
            group = afri_group(row)
            if group:
                yield group,row['message_text_redacted'],'',row['source_type'],row['country']
    # This small dataset has a different target and uncertain provenance. Keep it separate.
    with (DATA/'recruiter_v1.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            if row['label'] in {'legitimate','harvesting'}:
                yield 'cata_'+row['label'],row['text'],'','email_or_linkedin','cata'


def summarize(rows):
    report = dict(n=len(rows), channels=dict(Counter(r['channel'] for r in rows)),
                  sources=dict(Counter(r['source'] for r in rows)),
                  findings=dict(Counter(k for r in rows for k in r['categories'])),
                  no_findings=sum(not r['categories'] for r in rows))
    for name in ('classifier','policy'):
        values = [r[name] for r in rows]
        report[name] = dict(median=median(values), flagged={
            str(t):sum(v>=t for v in values) for t in CUTOFFS})
    return report


def distinct_templates(keys):
    """Greedy, test-first representatives for a sensitivity analysis only."""
    vectors = TfidfVectorizer(analyzer='char_wb', ngram_range=(3,5)).fit_transform(keys)
    cosine = (vectors @ vectors.T).toarray()
    selected = []
    for i in range(len(keys)):
        if not any(cosine[i,j] >= .85 for j in selected):
            selected.append(i)
    return selected


def evaluate():
    meta = metrics()['metrics']
    training = DATA/'fake_job_postings.csv'
    if not meta or meta['dataset_sha256']!=sha256(training):
        raise ValueError('Model or original dataset mismatch')
    # Exclude exact matches against the entire development corpus, including the old holdout.
    known = set(map(normalize,load_frame(training)['__text']))
    seen, templates = set(), []
    skipped = Counter()
    cohorts = defaultdict(list)
    for group, message, split, channel, source in messages():
        key = normalize(message)
        if not key or len(message)>50000:
            raise ValueError('Invalid input size')
        if key in known or key in seen:
            skipped['development_overlap' if key in known else 'duplicate']+=1
            continue
        seen.add(key)
        result = analyze(message)
        ml = result['detectors']['ml_classifier']
        if ml['status']!='available' or ml['model_version']!=meta['model_version']:
            raise RuntimeError('Classifier failed or changed during evaluation')
        item = dict(classifier=ml['score'], policy=result['risk_score'],
                    categories={f['category'] for f in result['findings']},channel=channel,source=source)
        cohorts[group].append(item)
        if group=='shield':
            cohorts['shield_'+split].append(item)
            if source=='imc2025':
                cohorts['shield_imc'].append(item)
            if re.search(r'<(?:url|phone_number|number|email_address)>',key):
                cohorts['shield_masked'].append(item)
            if len(key.split())<=30:
                cohorts['shield_short'].append(item)
            # Sensitivity check only. Normalize numbers and punctuation before grouping.
            template = ' '.join(re.findall(r'[a-z]+',re.sub(r'\d+',' number ',key)))
            templates.append(template or key)
    cohorts['shield_templates'] = [cohorts['shield'][i] for i in distinct_templates(templates)]
    return dict(classifier=meta['model_version'],policy=VERSION,artifact_sha256=meta['artifact_sha256'],
                development_sha256=meta['dataset_sha256'],inputs={k:v[1] for k,v in FILES.items()},
                excluded=dict(skipped),cohorts={k:summarize(v) for k,v in sorted(cohorts.items())})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--download',action='store_true',help='Fetch missing pinned datasets')
    args=parser.parse_args()
    check_inputs(args.download)
    report=evaluate()
    (ROOT/'ml'/'recruitment_results.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print('Excluded:',report['excluded'])
    for name,r in report['cohorts'].items():
        print(name,r['n'],r['classifier']['flagged'],r['policy']['flagged'],r['no_findings'])
