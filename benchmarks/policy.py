"""Exact-origin, pinned-address networking for disposable benchmark sites."""
import asyncio
import ipaddress
from urllib.parse import urlsplit
from agentra.egress import EgressProxy


def origin(url):
    p = urlsplit(url)
    if p.scheme not in {'http', 'https'} or not p.hostname or p.username or p.password:
        raise ValueError('Expected credential-free HTTP(S) URL')
    return p.scheme, p.hostname.lower(), p.port or (443 if p.scheme == 'https' else 80)


class BenchmarkPolicy:
    def __init__(self, destinations):
        if not isinstance(destinations, dict) or not destinations:
            raise ValueError('Explicit benchmark destinations are required')
        self.origins = {}
        self.connections = {}
        for url, addresses in destinations.items():
            key = origin(url)
            if urlsplit(url).path not in {'', '/'} or urlsplit(url).query or urlsplit(url).fragment:
                raise ValueError('Destination keys must be origins, not page URLs')
            if not isinstance(addresses, list) or not addresses:
                raise ValueError('Each origin needs explicit pinned IP addresses')
            ips = [str(ipaddress.ip_address(a)) for a in addresses]
            if any(ipaddress.ip_address(a).is_multicast or ipaddress.ip_address(a).is_unspecified for a in ips):
                raise ValueError('Multicast/unspecified destinations are forbidden')
            self.origins[key] = ips
            connection = key[1:]
            if connection in self.connections and self.connections[connection] != ips:
                raise ValueError('Conflicting address pins')
            self.connections[connection] = ips

    async def validate(self, url):
        if origin(url) not in self.origins:
            raise ValueError('Outside configured benchmark origins')


class BenchmarkProxy(EgressProxy):
    def __init__(self, policy):
        super().__init__()
        self.policy = policy

    def allowed_port(self, scheme, port):
        return any(key[0] == scheme and key[2] == port for key in self.policy.origins)

    def allowed_destination(self, scheme, host, port):
        return (scheme, host.lower(), port) in self.policy.origins

    async def connect(self, host, port):
        addresses = self.policy.connections.get((host.lower(), port))
        if not addresses:
            raise ValueError('Outside configured benchmark connections')
        for address in addresses:
            try:
                return await asyncio.open_connection(address, port)
            except OSError:
                continue
        raise OSError('Pinned benchmark destination unavailable')
