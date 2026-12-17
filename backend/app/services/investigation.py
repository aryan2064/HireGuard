"""Source-local, explainable triage. Scores are policy points, not probabilities."""
import re
from .classifier import predict

VERSION = 'evidence-rules-0.5'
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b", re.I)
URL_RE = re.compile(r"https?://[^\s<>]+", re.I)
PHONE_RE = re.compile(r"(?<!\w)\+?\d[\d ()-]{8,18}\d(?!\w)")
MONEY = r'(?:₹|\$|\b(?:inr|usd|rs\.?))\s*\d[\d,]*(?:\.\d+)?'
FEE = r'\b(?:application|processing|refundable|registration|onboarding|security|equipment|activation|training|interview|verification|joining|recruitment)\s+(?:fees?|deposits?|payment|charge)\b'
PAY = r'\b(?:pay|send|remit|transfer|deposit|wire)\b'
REQUEST = r'\b(?:share|send|upload|reply|provide|submit|confirm|forward|attach|give|need|request|require)\b'
SENSITIVE = r'\b(?:passport|aadhaar|aadhar|pan (?:card|number)|tax id|bank (?:account|details|confirmation)|selfie holding|national id|identity documents?)\b'
DENIAL = re.compile(r"\b(?:never|no|without|do not|does not|don['’]t|won['’]t|will not|not required|not necessary|beware of|avoid)\b", re.I)

# Category, points, evidence pattern, interpretation, suggested action
RULES = [
    ('cheque_forwarding', 90, r'\b(?:cheque|check)\b.{0,240}?\b(?:send|forward|wire|transfer)\b.{0,100}?\b(?:vendor|supplier|balance|remaining|remainder|rest|excess)\b',
     'A cheque is paired with instructions to forward funds.', 'Do not forward funds from a cheque. Contact your bank independently.'),
    ('credential_request', 90, REQUEST+r'.{0,80}?\b(?:otp|one.time (?:code|password)|password|upi pin|cvv)\b',
     'The sender asks for a secret or authentication code.', 'Keep passwords, PINs and one-time codes private.'),
    ('identity_request', 60, REQUEST+r'.{0,100}?'+SENSITIVE,
     'The message asks for sensitive identity or banking information.', 'Withhold identity documents until you verify the employer and the submission channel.'),
    ('payment_request', 78, PAY+r'\s+(?:(?:the|a|an|your|us|of|now|exactly|refundable|mandatory|amount|security|onboarding|fee|deposit|registration|training|processing|verification|to|our|vendor)\s+){0,7}(?:'+MONEY+'|'+FEE+r'|\d[\d,]*\s*(?:via|to|by)\s+(?:upi|wallet))|'+FEE+r'.{0,40}?'+MONEY+'|'+MONEY+r'.{0,32}?'+FEE,
     'A payment instruction appears in recruitment evidence.', 'Pause payment and verify the request through the employer’s official careers office.'),
    ('equipment_purchase', 76, r'\b(?:buy|purchase|order)\b.{0,48}?\b(?:laptop|equipment|computer|kit)\b.{0,60}?\b(?:vendor|supplier|own expense|before joining)\b',
     'The candidate is directed to buy equipment.', 'Confirm equipment arrangements independently before buying anything.'),
    ('payment_language', 50, FEE, 'A recruitment fee or deposit is mentioned.', 'Ask the employer to confirm its fee policy in writing.'),
    ('urgency', 15, r'\b(?:urgent(?:ly)?|immediately|act now|limited slots?|within (?:the next )?\d+ (?:minutes?|mins?|hours?)|expires? (?:today|tonight)|immediate (?:joining|onboarding))\b',
     'The sender sets a short deadline.', 'Take time to verify the offer independently.'),
    ('no_interview', 12, r'\b(?:no interview(?:s)?(?: is)?(?: required)?|without (?:an )?interview)\b',
     'The sender describes selection without an interview.', 'Confirm the hiring process with the employer.'),
    ('contact_channel', 8, r'\b(?:whatsapp|telegram)\b', 'A messaging app is mentioned.', 'Verify the contact using an employer directory.'),
]
COMPILED = [(key, points, re.compile(pattern, re.I | re.S), why, action)
            for key, points, pattern, why, action in RULES]


def finding(source, category, points, start, end, why, action):
    return dict(category=category, score=points, severity='high' if points >= 60 else 'medium',
                method=VERSION, source_id=source['id'], start=start, end=end,
                evidence=source['content'][start:end], explanation=why, action=action)


def scan(source):
    text = source['content']
    seen = set()
    for key, points, pattern, why, action in COMPILED:
        if key == 'payment_language' and 'payment_request' in seen:
            continue
        for match in pattern.finditer(text):
            start, end = match.span()
            prefix = re.split(r'[.!?;\n]|\b(?:but|however)\b', text[max(0,start-95):start], flags=re.I)[-1]
            if key not in {'no_interview','cheque_forwarding'}:
                if DENIAL.search(prefix) or DENIAL.search(match.group()):
                    continue
                if re.match(r'\s+(?:is |are )?(?:not required|never requested|waived)\b', text[end:], re.I):
                    continue
            if key == 'payment_request':
                if re.search(r'\b(?:we|company|employer)\s+(?:will\s+)?$', prefix, re.I):
                    continue
                if match.group().lower().startswith('pay ') and not re.search(
                    r'\b(?:fee|deposit|to|upi|registration|equipment|verify|secure|before|via|onboarding|training|application|processing|refundable|immediately|within|today|now|for)\b',
                    prefix[-40:] + match.group() + text[end:end+65], re.I):
                    continue
                if re.search(r'\b(?:salary|compensation|per annum|per year|per month|hourly|annual|monthly|weekly|pay range|pay rate)\b', match.group()+text[end:end+16], re.I):
                    continue
            seen.add(key)
            yield finding(source,key,points,start,end,why,action)
            break


def analyze(text: str, attached=()):
    from .verification import verify
    from .consistency import compare
    sources = [{'id':'original','source_type':'text','content':text}, *attached]
    combined = '\n\n'.join(s['content'] for s in sources)
    verification = verify(combined)
    consistency = compare(sources)
    findings = [f for s in sources for f in scan(s)]
    for check in verification['checks']:
        if check['name']=='email_url_consistency' and not check['result']['matched']:
            source = next(s for s in sources if URL_RE.search(s['content']))
            match = URL_RE.search(source['content'])
            f = finding(source,'domain_mismatch',18,*match.span(),
                        'None of the email domains match the supplied website hosts.',
                        'Find the company website independently and confirm the recruiter’s address.')
            f['related_source_ids'] = [s['id'] for s in sources if EMAIL_RE.search(s['content'])]
            findings.append(f)
    findings.sort(key=lambda f:-f['score'])
    # Count correlated money patterns once, even when repeated across attachments.
    weights = {f['category']:f['score'] for f in findings}
    money = max((weights.pop(k,0) for k in ('payment_request','payment_language','cheque_forwarding','equipment_purchase')),default=0)
    rules = min(100, money + sum(weights.values()))
    ml = predict(combined)
    score = rules
    if ml['status']=='available':
        # Independent routes to review. A low model estimate never hides a rule alert.
        score = max(rules, ml['score'])
    if consistency['conflicts']:
        score = max(score,25)
    assessment = ('High detected risk' if score>=75 else 'Elevated risk' if score>=50
                  else 'Caution advised' if score>=25 else 'Low detected risk')
    detectors = {'rules': {'status':'available','score':rules,'model_version':VERSION},
                 'ml_classifier': ml,
                 'domain_verification': {'status':verification['status'],'score':None},
                 'source_consistency': {'status':consistency['status'],'score':None}}
    return dict(risk_score=score, assessment=assessment, findings=findings,
                coverage=round(100*sum(d['status']=='available' for d in detectors.values())/len(detectors),2),
                verification=verification, consistency=consistency, detectors=detectors,
                entities={'emails':sorted(set(EMAIL_RE.findall(combined))),
                          'urls':sorted(set(URL_RE.findall(combined))),
                          'phones':sorted({re.sub(r'\D','',p) for p in PHONE_RE.findall(combined)
                                           if 10<=len(re.sub(r'\D','',p))<=15})})
