import re
from collections import defaultdict
from itertools import combinations

PAYMENT = re.compile(
    r'\b(?:upi(?:\s+id|\s+recipient)?|payment identifier|deposit.{0,50}?\bto)'
    r'(?:\s*[:=-]\s*|\s+)([\w.+-]+@[\w.-]+)', re.I,
)


def build_graph(investigations, texts=None):
    """Group cases by exact identifiers. Similarity never creates an identity link."""
    cases = {}
    identifiers = {}
    edges = []
    owners = defaultdict(set)
    parent = {}
    payments = set()

    def root(key):
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    for record in investigations:
        case = f'investigation:{record.id}'
        parent[case] = case
        cases[case] = dict(id=case,type='investigation',label=record.title)
        for kind,values in (record.entities or {}).items():
            for raw in values or []:
                value = str(raw).strip()
                if not value:
                    continue
                # Preserve case-sensitive URL paths.
                key = kind + ':' + (value if kind=='urls' else value.lower())
                identifiers.setdefault(key,dict(id=key,type=kind.rstrip('s'),label=value))
                owners[key].add(case)
        if texts:
            for text in texts[record.id]:
                for handle in PAYMENT.findall(text):
                    handle=handle.rstrip('.')
                    payments.add(handle.lower())
                    key='emails:'+handle.lower()
                    identifiers.setdefault(key,dict(id=key,type='payment',label=handle))
                    owners[key].add(case)

    for key,group in owners.items():
        node=identifiers[key]
        if key.startswith('emails:') and node['label'].lower() in payments:
            node['type']='payment'
        node['count']=len(group)
        first=min(group)
        for case in sorted(group):
            parent[root(case)]=root(first)
            edges.append(dict(source=case,target=key,relation='USES_'+node['type'].upper()+'S'))
        for left,right in combinations(sorted(group),2):
            edges.append(dict(source=left,target=right,relation='SHARES_IDENTIFIER',identifier=key))

    groups=defaultdict(list)
    for case in cases:
        groups[root(case)].append(case)
    clusters=[]
    for group in groups.values():
        cluster=min(group)
        if len(group)>1:
            clusters.append(dict(id=cluster,size=len(group),label=cases[group[0]]['label']))
        for case in group:
            cases[case]['cluster']=cluster
    for key,node in identifiers.items():
        node['cluster']=cases[min(owners[key])]['cluster']
    nodes=sorted([*cases.values(),*identifiers.values()],key=lambda n:n['cluster'])
    return dict(nodes=nodes,edges=edges,clusters=clusters,
                stats=dict(investigations=len(cases),nodes=len(nodes),edges=len(edges)))


def scoped(graph, record_id):
    case='investigation:'+record_id
    edges=[e for e in graph['edges'] if case in (e['source'],e['target'])]
    ids={case}
    for edge in edges:
        ids.update((edge['source'],edge['target']))
    nodes=[n for n in graph['nodes'] if n['id'] in ids]
    return dict(nodes=nodes,edges=edges,stats=dict(nodes=len(nodes),edges=len(edges),
                investigations=sum(n['type']=='investigation' for n in nodes)))
