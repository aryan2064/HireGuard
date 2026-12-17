from types import SimpleNamespace
from app.services.similarity import similar

def test_similarity_returns_ranked_match():
    first = SimpleNamespace(id='a', title='A', text='refundable onboarding deposit software internship')
    second = SimpleNamespace(id='b', title='B', text='temporary onboarding deposit software intern')
    result = similar(first, [first, second])
    assert result['status'] == 'available'
    assert result['matches'][0]['investigation_id'] == 'b'
