from types import SimpleNamespace
from app.services.graph import build_graph

def test_graph_connects_shared_identifiers():
    records = [
        SimpleNamespace(id='a', title='A', entities={'emails': ['hr@example.com']}),
        SimpleNamespace(id='b', title='B', entities={'emails': ['hr@example.com']}),
    ]
    result = build_graph(records)
    assert result['stats']['investigations'] == 2
    assert any(edge['relation'] == 'SHARES_IDENTIFIER' for edge in result['edges'])

def test_payment_context_and_transitive_cluster():
    records = [
        SimpleNamespace(id='a',title='Synthetic A',entities={'emails':['upistaff@example.test']}),
        SimpleNamespace(id='b',title='Synthetic B',entities={'phones':['1234567890']}),
        SimpleNamespace(id='c',title='Synthetic C',entities={'phones':['1234567890']}),
    ]
    graph = build_graph(records, {
        'a':['Contact upistaff@example.test', 'Payment channel: UPI\nRecipient: repeat@bank'],
        'b':['Payment identifier: REPEAT@bank.'],
        'c':['Call 1234567890'],
    })
    assert [g['size'] for g in graph['clusters']]==[3]
    assert [n['label'] for n in graph['nodes'] if n['type']=='payment']==['repeat@bank']
    assert len([e for e in graph['edges'] if e['relation']=='SHARES_IDENTIFIER'])==2
