"""Train a separate, local research model. No raw messages in the model or logs."""
import argparse
from collections import Counter, defaultdict
import csv
import io
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

import numpy as np
from sklearn import __version__ as sklearn_version
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.feature_extraction.text import HashingVectorizer
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ml'))
sys.path.insert(0,str(ROOT/'backend'))
from evaluate_recruitment import DATA, FILES, check_inputs, messages, distinct_templates, normalize as benchmark_key
from train import sha256
from app.services.message_classifier import VERSION, SCHEMA, features, normalize, score

HASHES = {
    "2018.zip": "dada4805b5941b23330ba5f93659024c02035c6d4f84f05327b1e9bb2e6918f8",
    "2019.zip": "e7a59e920a825c92136b8ca02667b5a9346e236805c0c592679732767f84206d",
    "2020.zip": "02d2210eee0407dfddac5fa2d9bff94649c9b6f0ede6e69c5f1fe2b68951da03",
    "2021.zip": "14c21f4ce8bf1740293aca1304615ed3c41e8d646d690ed3322110a20038a6b0",
    "2022.zip": "0b70b7dde6b5be1c10262727cdf6771ed1def7527c3aa7bcdbebe9337dbe6a33",
    "in.zip": "fd30d5e135da4efe0d6433dec65fa5f4130d567e8ae7952afdee824dbadc69ec",
    "mail.zip": "b6d147d5d77e4e7d8fb05588fdb07f9700bcdd4b5549f29b4544c296ddef9dd4",
    "ph.zip": "5b56d22ed95599c41df85bd16739676c56310767facda1fb31ffbaac850c6c07"
}
OUT = ROOT/'ml/message_model'
SOURCES = {
    'ph.zip':'bwandowando/philippine-spam-sms-messages',
    'in.zip':'junioralive/india-spam-sms-classification',
    'mail.zip':'rasho330/job-application-email-anonymized-and-feature-rich',
}


def verify(download):
    for name,digest in HASHES.items():
        path = DATA/name
        if download and not path.exists():
            import httpx
            import hashlib
            url = ('https://www.kaggle.com/api/v1/datasets/download/'+SOURCES[name] if name in SOURCES else
                   'https://raw.githubusercontent.com/opmusic/SpamHunter_dataset/ee548cc9bb16629c764acc9d42d0f06d1cd51ae8/sms_spam_texts/'+name[:4]+'_tweet_sms.zip')
            buf = bytearray()
            with httpx.stream('GET',url,follow_redirects=True,timeout=60) as r:
                r.raise_for_status()
                for chunk in r.iter_bytes(65536):
                    buf.extend(chunk)
                    if len(buf)>2_000_000:
                        raise ValueError('Archive too large')
            if hashlib.sha256(buf).hexdigest()!=digest:
                raise ValueError('Unexpected release for '+name)
            with path.open('xb') as stream:
                stream.write(buf)
        if not path.exists() or sha256(path)!=digest:
            raise ValueError('Missing or changed archive: '+name)


TOPIC = re.compile(r'\b(?:jobs?|employment|vacanc\w+|recruit\w*|hiring|interview|part time|work from home|work at home|home based work|online work|earn from home|internship|jobseeker|apply for the position)\b')
MAIL = re.compile(r'\b(?:job|position|hiring|application|interview|apply|applying|role|candidate|recruitment|assessment|resume|employer|candidacy|internship)\b')


def candidates():
    for name in HASHES:
        with ZipFile(DATA/name) as z:
            for info in z.infolist():
                if info.filename.startswith('__MACOSX/') or info.is_dir():
                    continue
                if info.file_size>2_000_000 or not info.filename.endswith(('.txt','.csv')):
                    raise ValueError('Unexpected archive member')
                stream=io.StringIO(z.read(info).decode('utf-8-sig',errors='replace'))
                if name not in SOURCES:
                    for line in stream:
                        if TOPIC.search(normalize(line)):
                            yield line,1,'spamhunter_'+name[:4]
                else:
                    for row in csv.DictReader(stream):
                        if name=='mail.zip':
                            text=row['email_body']
                            if MAIL.search(normalize(text)):
                                yield text,0,'application_email'
                        elif name=='in.zip' and row['Label']=='ham':
                            yield row['Msg'],0,'india_ham'
                        else:
                            text=row['Msg'] if name=='in.zip' else row['text']
                            if TOPIC.search(normalize(text)):
                                yield text,1,'india_spam' if name=='in.zip' else 'ph_spam'


def previous():
    # Only a similarity exclusion index. No validation examples influence feature fitting.
    for part in ('train','val','test'):
        with (DATA/f'shield_{part}.csv').open(encoding='utf-8-sig',newline='') as stream:
            for row in csv.DictReader(stream):
                yield row['text']
    with (DATA/'afriscam.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            yield json.loads(line)['message_text_redacted']
    with (DATA/'recruiter_v1.csv').open(encoding='utf-8-sig',newline='') as stream:
        for row in csv.DictReader(stream):
            yield row['text']
    for path in (ROOT/'test').glob('*/recruiter_message.txt'):
        yield path.read_text(encoding='utf-8')


def clean(examples, reserved):
    unique={}
    excluded=Counter()
    conflicts=set()
    for text,label,origin in examples:
        key=normalize(text)
        if len(key.split())<5 or len(text)>50000:
            excluded['length']+=1
        elif key in unique:
            excluded['duplicates']+=1
            if unique[key][1]!=label:
                conflicts.add(key)
        else:
            unique[key]=(text,label,origin)
    for key in conflicts:
        del unique[key]
    excluded['conflicts']=len(conflicts)
    # Stateless word shingles avoid fitting vocabulary or IDF on evaluation data.
    vectorizer=HashingVectorizer(n_features=2**20,ngram_range=(2,3),binary=True,alternate_sign=False,
                                token_pattern=r'\b\w+\b')
    keys=list(unique)
    x=vectorizer.transform(keys)
    blocked=set()
    batch=[]
    def reject():
        sims=(x @ vectorizer.transform(batch).T).tocoo()
        blocked.update(sims.row[sims.data>=.7].tolist())
    for message in reserved:
        batch.append(normalize(message))
        if len(batch)==500:
            reject()
            batch.clear()
    if batch:
        reject()
    excluded['reserved_similar']=len(blocked)
    keep=[i for i in range(len(keys)) if i not in blocked]
    similarities=x[keep]@x[keep].T
    _,groups=connected_components(similarities>=.7,directed=False)
    return [unique[keys[i]] for i in keep],groups,dict(excluded)


def fit(rows,groups):
    y=np.array([label for _,label,_ in rows])
    x=np.array([list(features(text).values()) for text,_,_ in rows])
    # Keep generic SMS from dominating correspondence examples. Give each template equal mass.
    sizes=Counter(groups)
    w=np.array([1/sizes[g] for g in groups])
    targets={'spam':.50,'application_email':.35,'india_ham':.15}
    buckets=np.array(['spam' if label else src for _,label,src in rows])
    for bucket,share in targets.items():
        match=buckets==bucket
        if not match.any():
            raise ValueError('Missing class for fit')
        w[match]*=share*len(sizes)/w[match].sum()
    clf=LogisticRegression(alpha=1/.35,solver='lbfgs',max_iter=500).fit(x,y,sample_weight=w)
    return dict(version=VERSION,schema=SCHEMA,weights=dict(zip(features(''),clf.coef_[0].tolist())),
                bias=float(clf.intercept_[0]))


def rates(values):
    return dict(n=len(values),flagged={str(k):sum(v>=k for v in values) for k in (25,50,75)})


def train():
    check_inputs(False)
    rows,groups,excluded=clean(candidates(),previous())
    truth=np.array([r[1] for r in rows])
    splits=StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=83)
    held=defaultdict(list)
    for a,b in splits.split(truth,truth,groups):
        assert set(groups[a]).isdisjoint(groups[b])
        fold=fit([rows[i] for i in a],groups[a])
        for i in b:
            text,label,src=rows[i]
            value=score(text,fold)
            held['job_spam' if label else src].append(value)
            if src=='application_email' and re.search(r'\binterviews?\b',normalize(text)):
                held['email_mentions_interview'].append(value)
    model=fit(rows,groups)
    report=dict(version=VERSION,sklearn=sklearn_version,sha256=HASHES,excluded=excluded,
                groups=len(set(groups)),retained=dict(Counter(r[2] for r in rows)),
                grouped_out_of_fold={k:rates(v) for k,v in held.items()})
    OUT.mkdir(exist_ok=True)
    save('weights.json',model)
    report['weights_sha256']=sha256(OUT/'weights.json')
    save('training.json',report)
    print(json.dumps(report['retained']),report['groups'],excluded,report['grouped_out_of_fold'])


def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n',
                          encoding='utf-8',newline='\n')


def evaluate():
    check_inputs(False)
    digest=sha256(OUT/'weights.json')
    if digest!=json.loads((OUT/'training.json').read_text())['weights_sha256']:
        raise ValueError('Wrong model version')
    model=json.loads((OUT/'weights.json').read_text())
    cohorts=defaultdict(list)
    templates=[]
    seen=set()
    for group,text,split,_,_ in messages():
        key=benchmark_key(text)
        if key in seen:
            continue
        seen.add(key)
        value=score(text,model)
        cohorts[group].append(value)
        if split:
            cohorts[group+'_'+split].append(value)
        if group=='shield':
            templates.append(' '.join(re.findall(r'[a-z]+',re.sub(r'\d+',' number ',key))) or key)
            if len(key.split())<=30:
                cohorts['shield_short'].append(value)
    cohorts['shield_templates']=[cohorts['shield'][i] for i in distinct_templates(templates)]
    for path in sorted((ROOT/'test').glob('*/recruiter_message.txt')):
        i=int(path.parent.name[:2])
        group='synthetic_control' if i in (1,6,9,10,12) else 'synthetic_warning'
        cohorts[group].append(score(path.read_text(encoding='utf-8'),model))
    result={k:rates(v) for k,v in cohorts.items()}
    save('evaluation.json',dict(version=VERSION,weights_sha256=digest,cohorts=result,
                                inputs={k:v[1] for k,v in FILES.items()}))
    print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--download',action='store_true')
    p.add_argument('--evaluate',action='store_true')
    args=p.parse_args()
    if args.evaluate:
        evaluate()
    else:
        DATA.mkdir(exist_ok=True)
        if args.download:
            check_inputs(True)
        verify(args.download)
        train()
