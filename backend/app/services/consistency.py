import re
from decimal import Decimal
from .investigation import EMAIL_RE, MONEY, scan

SALARY_RE = re.compile(r'\b(?:salary|compensation|ctc|annual pay)\b[^\n.!?]{0,30}?('+MONEY+r'(?:\s*[-–]\s*\d[\d,]*)?(?:\s*(?:per month|monthly|per year|per annum|annually))?)', re.I)
ROLE_RE = re.compile(r'(?:^|\n)\s*(?:role|position|job title)\s*[:\-]\s*([^\n.]{2,80})',re.I)

def extract(content: str) -> dict:
    return {'salary': sorted({s.lower().replace(',', '') for s in SALARY_RE.findall(content)}),
            'emails': sorted({s.lower() for s in EMAIL_RE.findall(content)}),
            'roles': sorted({s.strip().lower() for s in ROLE_RE.findall(content)}),
            'fees': [f['evidence'] for f in scan({'id':'','content':content}) if f['category'].startswith('payment')]}

def compatible_pay(values):
    """A negotiated rate may fall within an advertised range in another pay period."""
    units, lows, highs = set(), [], []
    for amounts in values:
        if len(amounts) != 1:
            return False
        amount = amounts[0]
        currency = 'usd' if amount.startswith(('$', 'usd')) else 'inr'
        monthly = amount.endswith(('monthly','per month'))
        annual = amount.endswith(('per year','annually','per annum'))
        units.add((currency, monthly or annual))
        bounds = [Decimal(v)*(12 if monthly else 1) for v in re.findall(r'\d+(?:\.\d+)?',amount)]
        lows.append(bounds[0])
        highs.append(bounds[-1])
    return len(units)==1 and max(lows)<=min(highs)


def compare(sources: list[dict]) -> dict:
    extracted = [{'source_id': s['id'], 'source_type': s['source_type'], 'fields': extract(s['content'])} for s in sources]
    conflicts = []
    for field in ('salary', 'emails', 'roles'):
        populated = [(s['source_id'], s['fields'][field]) for s in extracted if s['fields'][field] and any(v for v in s['fields'][field])]
        values = {tuple(v) for _, v in populated}
        if len(values) > 1 and not (field=='salary' and compatible_pay(values)):
            conflicts.append({'field': field, 'severity': 'high' if field in ('salary', 'emails') else 'medium', 'sources': [{'source_id': sid, 'value': value} for sid, value in populated], 'explanation': f'{field.replace("_", " ").title()} differs across supplied sources.'})
    fee_sources = [s for s in extracted if s['fields']['fees']]
    if fee_sources and len(fee_sources) < len(extracted):
        conflicts.append({'field': 'newly_disclosed_fee', 'severity': 'high', 'sources': [{'source_id': s['source_id'], 'value': s['fields']['fees']} for s in fee_sources], 'explanation': 'A payment or fee appears in only some supplied sources.'})
    return {'status': 'available' if len(extracted) >= 2 else 'insufficient_evidence', 'sources': extracted, 'conflicts': conflicts}
