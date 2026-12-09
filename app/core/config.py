import os


def _int(name, default):
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _float(name, default):
    try:
        return float(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


class Config:
    __slots__ = (
        "host",
        "port",
        "total_timeout",
        "connect_timeout",
        "read_timeout",
        "dns_cache_ttl",
        "keepalive_timeout",
        "max_connections",
        "max_connections_per_host",
        "max_concurrency",
        "log_level",
    )

    def __init__(self):
        self.host = os.environ.get("HOST", "0.0.0.0")
        self.port = _int("PORT", 8199)
        self.total_timeout = _float("TOTAL_TIMEOUT", 145.0)
        self.connect_timeout = _float("CONNECT_TIMEOUT", 15.0)
        self.read_timeout = _float("READ_TIMEOUT", 60.0)
        self.dns_cache_ttl = _int("DNS_CACHE_TTL", 300)
        self.keepalive_timeout = _float("KEEPALIVE_TIMEOUT", 60.0)
        self.max_connections = _int("MAX_CONNECTIONS", 0)
        self.max_connections_per_host = _int("MAX_CONNECTIONS_PER_HOST", 0)
        self.max_concurrency = _int("MAX_CONCURRENCY", 0)
        self.log_level = os.environ.get("LOG_LEVEL", "warning")


CONFIG = Config()