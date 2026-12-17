import asyncio
import ipaddress
import socket
from urllib.parse import urlparse

MAX_BYTES = 1_000_000

def _validate(url: str) -> tuple[str,str]:
    if any(ord(c)<32 for c in url) or '\\' in url:
        raise ValueError('Invalid website address')
    parsed = urlparse(url)
    if parsed.scheme not in {'http', 'https'} or not parsed.hostname:
        raise ValueError('Only absolute HTTP(S) URLs are accepted')
    if parsed.username is not None or parsed.password is not None or parsed.port not in (None,80,443):
        raise ValueError('Use a public website on a standard port without credentials')
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == 'https' else 80), type=socket.SOCK_STREAM)}
    except OSError as exc:
        raise ValueError('Hostname could not be resolved') from exc
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if isinstance(ip, ipaddress.IPv6Address) and (
                ip.ipv4_mapped or ip.sixtofour or ip.teredo or ip in ipaddress.ip_network('64:ff9b::/96')):
            raise ValueError('Address translation is unsupported')
        if not ip.is_global or ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise ValueError('Private or reserved destinations are not allowed')
    if not addresses:
        raise ValueError("No public address found")
    return parsed.hostname, sorted(addresses)[0]

async def fetch_text(url: str) -> dict:
    import httpx
    from bs4 import BeautifulSoup
    try:
        async with asyncio.timeout(12):
            target = httpx.URL(url).copy_with(fragment=None)
            host, address = await asyncio.to_thread(_validate, str(target))
            async with httpx.AsyncClient(follow_redirects=False, trust_env=False, timeout=5) as client:
                # Connect only to the validated address, preserving TLS and the original Host.
                async with client.stream('GET',target.copy_with(host=address),
                        headers={'Host':target.netloc.decode(), 'Accept-Encoding':'identity'},
                        extensions={'sni_hostname':host.encode('idna').decode()}) as response:
                    if not response.is_success:
                        raise ValueError(f'Website returned HTTP {response.status_code}. Redirects are disabled.')
                    mime = response.headers.get('content-type','').split(';')[0].strip().lower()
                    if mime not in {'text/html','text/plain'} or response.headers.get('content-encoding','identity')!='identity':
                        raise ValueError('Expected uncompressed HTML or plain text')
                    length = response.headers.get('content-length')
                    if length and (not length.isdecimal() or len(length)>10 or int(length)>MAX_BYTES):
                        raise ValueError('Website response exceeds the 1 MB limit')
                    data = bytearray()
                    async for chunk in response.aiter_raw(chunk_size=32768):
                        if len(data)+len(chunk)>MAX_BYTES:
                            raise ValueError('Website response exceeds the 1 MB limit')
                        data.extend(chunk)
        def parse():
            if mime=='text/plain':
                return data.decode('utf-8',errors='replace').strip()
            soup = BeautifulSoup(bytes(data), 'html.parser')
            for element in soup(['script', 'style', 'noscript']):
                element.decompose()
            return soup.get_text(' ', strip=True)
        text = await asyncio.to_thread(parse)
        if len(text)>50000:
            raise ValueError('Page exceeds 50,000 characters. Paste a shorter section.')
        if not text:
            raise ValueError('Website contained no extractable text')
        return {'url': url, 'status': response.status_code, 'text': text}
    except (TimeoutError,httpx.HTTPError,httpx.InvalidURL) as exc:
        raise ValueError('Website request failed') from exc
