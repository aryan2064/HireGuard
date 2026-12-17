from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def similar(target, records: list, limit: int = 5) -> dict:
    if len(records) < 2 or not any(record.id == target.id for record in records):
        return {'status': 'insufficient_evidence', 'method': 'tfidf-cosine-0.1', 'matches': []}
    texts = [record.text for record in records]
    try:
        matrix = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=20000, sublinear_tf=True).fit_transform(texts)
        index = next(i for i, record in enumerate(records) if record.id == target.id)
        scores = cosine_similarity(matrix[index:index + 1], matrix).ravel()
        ranked = sorted(((float(score), record) for score, record in zip(scores, records) if record.id != target.id), key=lambda item: item[0], reverse=True)[:limit]
        return {'status': 'available', 'method': 'tfidf-cosine-0.1', 'matches': [{'investigation_id': record.id, 'title': record.title, 'score': round(score, 4)} for score, record in ranked]}
    except ValueError:
        return {'status': 'insufficient_evidence', 'method': 'tfidf-cosine-0.1', 'matches': []}
