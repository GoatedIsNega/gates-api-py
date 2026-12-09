import re

_PROXY = re.compile(r"^(?:(?P<scheme>[a-z0-9]+)://)?(?:(?P<user>[^:@]+):(?P<pw>[^@]*)@)?(?P<host>[^:@/]+):(?P<port>\d+)$")


class Proxy:
    __slots__ = ("url", "host", "port", "user", "password", "scheme")

    def __init__(self, url, host, port, user, password, scheme):
        self.url = url
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.scheme = scheme


def parse(raw):
    if not raw:
        return None
    text = raw.strip()
    if not text:
        return None
    if "://" not in text:
        text = "http://" + text
    match = _PROXY.match(text)
    if not match:
        return None
    scheme = (match.group("scheme") or "http").lower()
    host = match.group("host")
    port = match.group("port")
    if not host or not port:
        return None
    user = match.group("user")
    password = match.group("pw")
    if user or password:
        auth = f"{user or ''}:{password or ''}@"
    else:
        auth = ""
    url = f"{scheme}://{auth}{host}:{port}"
    return Proxy(url, host, port, user, password, scheme)
