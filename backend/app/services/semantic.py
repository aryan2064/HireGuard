"""Offline MiniLM inference. Keep bounded vectors in memory, never raw source text."""
import os
from collections import OrderedDict
from functools import lru_cache
from hashlib import sha256
from threading import Lock

import numpy as np

MODEL = os.getenv('HIREGUARD_EMBEDDING_MODEL', 'all-MiniLM-L6-v2')
METHOD = 'sentence-transformers/all-MiniLM-L6-v2' if MODEL in ('/opt/minilm','all-MiniLM-L6-v2') else MODEL
_vectors = OrderedDict()
_lock = Lock()


@lru_cache(maxsize=1)
def _model():
    os.environ['HF_HUB_OFFLINE'] = '1'
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(MODEL, device='cpu', local_files_only=True)
    except Exception:
        return None


def available():
    with _lock:
        return _model() is not None


def _embed(model, sources):
    # Chunk each document separately so an attachment after a long posting still contributes.
    digest = sha256()
    for source in sources:
        digest.update(sha256(source.encode()).digest())
    key = digest.digest()
    if key in _vectors:
        _vectors.move_to_end(key)
        return _vectors[key]
    chunks = []
    for source in sources:
        words = source.split()
        chunks.extend(' '.join(words[i:i+110]) for i in range(0,len(words),110))
    embeddings = model.encode(chunks, normalize_embeddings=True, show_progress_bar=False)
    mean = np.mean(embeddings,axis=0)
    norm = np.linalg.norm(mean)
    if not np.isfinite(norm) or norm == 0:
        raise ValueError('Invalid embedding')
    _vectors[key] = mean / norm
    if len(_vectors)>512:
        _vectors.popitem(last=False)
    return _vectors[key]


def similar(target, records, limit=5, texts=None):
    result = {'method':METHOD,'matches':[]}
    if len(records)<2 or not any(record.id==target.id for record in records):
        return dict(result,status='insufficient_evidence')
    with _lock:
        model = _model()
        if model is None:
            return dict(result,status='unavailable')
        def vector(record):
            return _embed(model,texts[record.id] if texts is not None else [record.text])
        try:
            base = vector(target)
            ranked = sorted(((float(np.clip(base @ vector(record),-1,1)),record)
                             for record in records if record.id!=target.id),
                            key=lambda pair:pair[0],reverse=True)[:limit]
            return dict(result,status='available',matches=[
                {'investigation_id':r.id,'title':r.title,'score':round(score,4)}
                for score,r in ranked])
        except Exception:
            return dict(result,status='error')
