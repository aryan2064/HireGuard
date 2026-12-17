import ipaddress
from urllib.parse import urlparse
from .investigation import URL_RE, EMAIL_RE

def verify_network(text: str) -> dict:
    try:
        import dns.resolver
    except ImportError:
        return {'status': 'unavailable', 'checks': []}
    domains = {urlparse(url).hostname.lower().rstrip('.') for url in URL_RE.findall(text) if urlparse(url).hostname}
    domains.update(email.rsplit('@', 1)[1].lower() for email in EMAIL_RE.findall(text))
    checks = []
    resolver = dns.resolver.Resolver(); resolver.timeout = 2; resolver.lifetime = 3
    for domain in sorted(domains):
        try:
            answers = resolver.resolve(domain, 'A')
            addresses = sorted({answer.to_text() for answer in answers})
            private = any(ipaddress.ip_address(address).is_private or ipaddress.ip_address(address).is_loopback for address in addresses)
            checks.append({'domain': domain, 'record': 'A', 'status': 'negative' if private else 'available', 'addresses': addresses, 'private_address': private})
        except Exception:
            checks.append({'domain': domain, 'record': 'A', 'status': 'unavailable', 'addresses': []})
        try:
            mx = sorted(str(answer.exchange).rstrip('.') for answer in resolver.resolve(domain, 'MX'))
            checks.append({'domain': domain, 'record': 'MX', 'status': 'available', 'mail_servers': mx})
        except Exception:
            checks.append({'domain': domain, 'record': 'MX', 'status': 'unavailable', 'mail_servers': []})
    return {'status': 'available' if checks else 'unavailable', 'checks': checks}
