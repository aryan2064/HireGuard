"""Experimental recruiter outreach screening. Scores are review signals, not fraud probabilities."""
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import unicodedata

VERSION = 'recruiter-outreach-0.1'
MODEL = Path(__file__).resolve().parents[3]/'ml/message_model/weights.json'

# Fixed concepts prevent storing any training vocabulary, phone numbers or sender names.
PATTERNS = {
    'opening': r'\b(?:job[s]?|vacanc\w+|opening[s]?|recruit\w*|hiring|employ\w*|position[s]?|role|internship)\b',
    'flexibility': r'\b(?:part time|flexible|spare time|extra income|side income|second income|free time|own time|full time or)\b',
    'remote': r'\b(?:from home|at home|online work|remote|work online|online job|home based|wfh|online part)\b',
    'simple_tasks': r'\b(?:simple tasks?|easy work|no experience|without experience|no skills|no qualifications|reviews?|ratings?|likes?|subscribe|optimisation|optimization|data entry|clicks?|packing|using your phone)\b',
    'earnings': r'\b(?:earn\w*|income|salary|commission\w*|profit[s]?|paying|paid|payout|wages?|remuneration)\b',
    'daily_rate': r'\b(?:daily|per day|a day|each day|every day|weekly|per hour|per task|an hour|per week|per review|per click)\b',
    'channels': r'\b(?:whats\s*app|telegram|whatsappme|wa me|t me|wechat|signal app|viber|skype)\b',
    'direct_contact': r'\b(?:reply|text me|interested|contact|call|message me|add me|join|reach me|inbox|chat|click|kindly|register|apply now)\b',
    'unsolicited': r'\b(?:dear candidate|dear applicant|your profile|selected|shortlisted|chosen|congratulations|we are looking|we are hiring|qualified|approved|found your|came across)\b',
    'deadline': r'\b(?:now|urgent\w*|immediate\w*|today|limited|hurry|within|asap|expires?)\b',
    'upfront': r'\b(?:fee[s]?|deposit|activation|refundable|payment|transfer|pay|purchase|equipment|vendor|cheque|wire|upi|prepaid)\b',
    'sensitive': r'\b(?:passport|aadhaar|otp|password|tax id|bank details|bank account|selfie|credentials)\b',
    'prior_application': r'\b(?:your application|applying|applied|application for|your interest|received your|thank you for|thanks for|your submission|your candidacy)\b',
    'process': r'\b(?:interview|assessment|discussion|panel|calendar|schedule|availability|meeting|feedback|resume|screening|reviewing|reviewed|next steps|portfolio)\b',
    'terms': r'\b(?:benefits|annual|leave|equity|full time|probation|notice period|per annum|per year|hybrid|responsibilities)\b',
    'safety': r'\b(?:never|do not|don t|no fees?|no payment|will not|beware|fraud|avoid|scam)\b',
}
COMPILED = {k:re.compile(p) for k,p in PATTERNS.items()}
SCHEMA = sha256(json.dumps(PATTERNS,sort_keys=True).encode()).hexdigest()


def normalize(message):
    text = unicodedata.normalize('NFKC',message).casefold()
    text = re.sub(r'<[^>\n]{1,70}>|https?://\S+|www\.\S+|\S+@\S+|\b\w+\.(?:com|org|net|in|ph)\b\S*',' ',text)
    return ' '.join(re.findall('[a-z]+',text))


def features(message):
    text = normalize(message)
    bits = {name:int(bool(regex.search(text))) for name,regex in COMPILED.items()}
    bits['earnings_pitch'] = bits['earnings'] * max(bits['daily_rate'],bits['flexibility'],bits['simple_tasks'])
    bits['channel_pitch'] = bits['channels'] * max(bits['direct_contact'],bits['earnings'],bits['opening'])
    bits['application_process'] = bits['process'] * bits['prior_application']
    return bits


def score(message, model):
    if not message.strip() or model['version']!=VERSION or model['schema']!=SCHEMA:
        raise ValueError('Missing input or incompatible outreach model')
    x = features(message)
    if x.keys()!=model['weights'].keys():
        raise ValueError('Incompatible outreach features')
    margin = model['bias']+sum(model['weights'][k]*v for k,v in x.items())
    if not math.isfinite(margin):
        raise ValueError('Invalid model score')
    return round(100/(1+math.exp(-max(-50,min(50,margin)))),2)


@lru_cache(maxsize=1)
def load_model(path):
    return json.loads(path.read_text(encoding='utf-8'))


def predict(message, path=MODEL):
    try:
        value = score(message,load_model(path))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return dict(status='unavailable',score=None,model_version=None)
    return dict(status='available',score=value,model_version=VERSION)
