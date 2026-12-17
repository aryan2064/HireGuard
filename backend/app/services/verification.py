from urllib.parse import urlparse
from .investigation import EMAIL_RE, URL_RE

PUBLIC_EMAIL_DOMAINS = {'gmail.com', 'outlook.com', 'hotmail.com', 'yahoo.com', 'proton.me', 'protonmail.com'}

def _distance(left: str, right: str) -> int:
    previous = list(range(len(right) + 1))
    for i, char in enumerate(left, 1):
        current = [i]
        for j, other in enumerate(right, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (char != other)))
        previous = current
    return previous[-1]

def verify(text: str) -> dict:
    emails = sorted(set(EMAIL_RE.findall(text)))
    urls = sorted(set(URL_RE.findall(text)))
    checks = []
    domains = set()
    url_domains = set()
    for url in urls:
        try:
            parsed = urlparse(url)
            host = (parsed.hostname or '').lower().rstrip('.')
        except ValueError:
            host = ''
        if len(host)>253:
            host = ''
        if host:
            url_domains.add(host)
            domains.add(host)
            checks.append({'name': 'url_syntax', 'status': 'available', 'result': {'url': url, 'scheme': parsed.scheme, 'hostname': host, 'https': parsed.scheme == 'https'}, 'explanation': 'The URL was parsed locally; this does not establish that the website is legitimate.'})
        else:
            checks.append({'name': 'url_syntax', 'status': 'negative', 'result': {'url': url}, 'explanation': 'The URL has no usable hostname.'})
    for email in emails:
        domain = email.rsplit('@', 1)[1].lower()
        domains.add(domain)
        checks.append({'name': 'email_domain', 'status': 'available', 'result': {'email': email, 'domain': domain, 'public_provider': domain in PUBLIC_EMAIL_DOMAINS}, 'explanation': 'A public mailbox is a consistency signal, not proof of fraud or legitimacy.'})
    if emails and url_domains:
        email_domains = {e.rsplit('@', 1)[1].lower() for e in emails}
        matched = any(email_domain == url_domain or email_domain.endswith('.' + url_domain) or url_domain.endswith('.' + email_domain) for email_domain in email_domains for url_domain in url_domains)
        checks.append({'name': 'email_url_consistency', 'status': 'available', 'result': {'matched': matched, 'email_domains': sorted(email_domains), 'url_domains': sorted(url_domains)}, 'explanation': 'Email and website domains are compared textually; affiliation still requires independent confirmation.'})
        if not matched and len(email_domains)*len(url_domains)<=100 and all(len(d)<=253 for d in email_domains):
            closest = min(((_distance(email_domain, url_domain), email_domain, url_domain) for email_domain in email_domains for url_domain in url_domains), default=None)
            checks.append({'name': 'domain_distance', 'status': 'available', 'result': {'closest': closest}, 'explanation': 'A mismatch between recruiter email and referenced website domains may indicate separate infrastructure or a lookalike; it requires independent review.'})
    return {'status': 'available' if checks else 'unavailable', 'checks': checks, 'domains': sorted(domains)}
