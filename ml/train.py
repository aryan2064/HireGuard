"""Train HireGuard's reproducible text baseline from an EMSCAD-style CSV.

Usage: python ml/train.py --csv ml/datasets/job_postings.csv
The script requires a fraud label column named fraudulent (or fraud).
"""
import argparse
import json
from pathlib import Path
import hashlib
import numpy as np
import sklearn
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import average_precision_score, brier_score_loss, confusion_matrix, classification_report, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

TEXT_COLUMNS = ('title', 'description', 'requirements', 'benefits', 'company_profile', 'location', 'employment_type', 'required_experience', 'required_education', 'industry', 'function')

def load_frame(path: Path):
    frame = pd.read_csv(path)
    label = next((c for c in ('fraudulent', 'fraud', 'is_fraudulent') if c in frame.columns), None)
    if label is None:
        raise ValueError('CSV must contain one of: fraudulent, fraud, is_fraudulent')
    available = [c for c in TEXT_COLUMNS if c in frame.columns]
    if not available:
        raise ValueError('CSV has none of the supported text columns')
    frame = frame.copy()
    frame['__text'] = frame[available].fillna('').astype(str).agg(' '.join, axis=1).str.replace(r'\s+', ' ', regex=True).str.strip()
    labels = pd.to_numeric(frame[label], errors='raise')
    if not labels.isin([0,1]).all():
        raise ValueError('Expected binary labels')
    frame['__label'] = labels.astype(int)
    frame = frame[frame['__text'].str.len() > 0]
    return frame

SEED = 67
VERSION = 'tfidf-logistic-regression-calibrated-0.3'


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def split_frame(frame):
    # Keep one representative per normalized model input. Exclude ambiguous labels entirely.
    keys = frame['__text'].str.normalize('NFKC').str.casefold().str.replace(r'\s+', ' ', regex=True).str.strip()
    conflict = frame.groupby(keys)['__label'].transform('nunique') > 1
    unique = frame.loc[~conflict & ~keys.duplicated()].copy()
    train, test = train_test_split(unique, test_size=.2, random_state=SEED, stratify=unique['__label'])
    overlap = set(keys.loc[train.index]).intersection(keys.loc[test.index])
    if overlap:
        raise ValueError('Input overlap detected')
    split = dict(seed=SEED, group_key='NFKC, casefold, whitespace', train=len(train), test=len(test),
                 test_fraud=int(test['__label'].sum()), overlap=len(overlap),
                 conflicting_rows=int(conflict.sum()), duplicates_removed=len(frame)-len(unique)-int(conflict.sum()))
    return train, test, split


def diagnostics(labels, scores):
    labels, scores = np.asarray(labels), np.asarray(scores)
    thresholds = []
    for cutoff in (.25, .50, .75):
        predicted = scores >= cutoff
        tn, fp, fn, tp = confusion_matrix(labels, predicted, labels=[0,1]).ravel().tolist()
        thresholds.append(dict(threshold=cutoff, tn=tn, fp=fp, fn=fn, tp=tp,
                               precision=precision_score(labels,predicted,zero_division=0),
                               recall=recall_score(labels,predicted,zero_division=0)))
    bins = []
    index = np.minimum((scores*10).astype(int),9)
    for i in range(10):
        mask = index==i
        bins.append(dict(lower=i/10, count=int(mask.sum()),
                         predicted=float(scores[mask].mean()) if mask.any() else None,
                         observed=float(labels[mask].mean()) if mask.any() else None))
    return dict(thresholds=thresholds, reliability=bins)


def train(csv_path: Path, output_dir: Path):
    frame = load_frame(csv_path)
    training, test, split = split_frame(frame)
    x_train, y_train = training['__text'], training['__label']
    x_test, y_test = test['__text'], test['__label']
    pipeline = Pipeline([('tfidf', TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=120000, sublinear_tf=True)), ('classifier', LogisticRegression(max_iter=1000, class_weight='balanced', random_state=42))])
    # Calibration is learned only from the training partition. The held-out test
    # partition remains untouched for the reported metrics.
    calibrated = CalibratedClassifierCV(pipeline, method='sigmoid', cv=3)
    calibrated.fit(x_train, y_train)
    probabilities = calibrated.predict_proba(x_test)[:, 1]
    predictions = (probabilities >= .5).astype(int)
    metrics = {'model_version': VERSION, 'sklearn_version':sklearn.__version__,
               'dataset_sha256':sha256(csv_path), 'split':split, **diagnostics(y_test,probabilities),
                'calibration': {'method': 'sigmoid', 'fit_partition': 'training_only', 'evaluation_partition': 'held_out_test'}, 'rows': int(len(frame)), 'fraud_rows': int(frame['__label'].sum()), 'precision': precision_score(y_test, predictions, zero_division=0), 'recall': recall_score(y_test, predictions, zero_division=0), 'f1': f1_score(y_test, predictions, zero_division=0), 'pr_auc': average_precision_score(y_test, probabilities), 'brier_score': brier_score_loss(y_test, probabilities), 'classification_report': classification_report(y_test, predictions, output_dict=True, zero_division=0)}
    output_dir.mkdir(parents=True, exist_ok=True)
    model = output_dir / 'fraud_classifier.joblib.tmp'
    report = output_dir / 'metrics.json.tmp'
    joblib.dump(calibrated, model)
    metrics['artifact_sha256'] = sha256(model)
    report.write_text(json.dumps(metrics, indent=2, allow_nan=False), encoding='utf-8')
    model.replace(output_dir / 'fraud_classifier.joblib')
    report.replace(output_dir / 'metrics.json')
    return metrics

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--csv', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, default=Path('ml/artifacts'))
    args = parser.parse_args()
    print(json.dumps(train(args.csv, args.output_dir), indent=2))
