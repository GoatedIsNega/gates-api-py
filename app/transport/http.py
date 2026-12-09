import asyncio
import gzip
import zlib

import aiohttp
import brotli

from app.core.config import CONFIG

_ENCODINGS = ("br", "gzip", "deflate")


def _decode(raw, encoding):
    if not raw:
        return ""
    label = (encoding or "").strip().lower()
    try:
        if label == "br":
            raw = brotli.decompress(raw)
        elif label == "gzip":
            raw = gzip.decompress(raw)
        elif label == "deflate":
            try:
                raw = zlib.decompress(raw)
            except zlib.error:
                raw = zlib.decompress(raw, -zlib.MAX_WBITS)
    except Exception:
        pass
    return raw.decode("utf-8", "replace")


class HeaderBag:
    __slots__ = ("_headers",)

    def __init__(self, headers):
        self._headers = headers

    def get(self, name, default=None):
        try:
            return self._headers.get(name, default)
        except Exception:
            return default

    def getall(self, name, default=None):
        try:
            return self._headers.getall(name, [] if default is None else default)
        except Exception:
            value = self._headers.get(name)
            return [value] if value else []


class Response:
    __slots__ = ("status", "text", "url", "headers")

    def __init__(self, status, text, url, headers):
        self.status = status
        self.text = text
        self.url = url
        self.headers = headers


class HttpClient:
    __slots__ = ("_session", "_connector")

    def __init__(self):
        self._session = None
        self._connector = None

    async def start(self):
        if self._session is not None:
            return
        self._connector = aiohttp.TCPConnector(
            limit=CONFIG.max_connections,
            limit_per_host=CONFIG.max_connections_per_host,
            ttl_dns_cache=CONFIG.dns_cache_ttl,
            keepalive_timeout=CONFIG.keepalive_timeout,
            enable_cleanup_closed=False,
            force_close=False,
            ssl=False,
        )
        self._session = aiohttp.ClientSession(
            connector=self._connector,
            timeout=aiohttp.ClientTimeout(
                total=CONFIG.total_timeout,
                connect=CONFIG.connect_timeout,
                sock_read=CONFIG.read_timeout,
            ),
            auto_decompress=False,
            skip_auto_headers=None,
            raise_for_status=False,
        )

    async def close(self):
        session = self._session
        self._session = None
        connector = self._connector
        self._connector = None
        if session is not None:
            await session.close()
        if connector is not None:
            await connector.close()

    @property
    def session(self):
        return self._session

    async def request(self, method, url, headers=None, data=None, json=None, proxy=None, params=None):
        session = self._session
        if session is None:
            await self.start()
            session = self._session
        async with session.request(
            method,
            url,
            headers=headers,
            data=data,
            json=json,
            params=params,
            proxy=proxy,
            ssl=False,
            allow_redirects=True,
        ) as resp:
            raw = await resp.read()
            body = _decode(raw, resp.headers.get("Content-Encoding"))
            return Response(resp.status, body, str(resp.url), HeaderBag(resp.headers))


CLIENT = HttpClient()


async def fetch(method, url, headers=None, data=None, json=None, proxy=None, params=None):
    return await CLIENT.request(
        method, url, headers=headers, data=data, json=json, proxy=proxy, params=params
    )


async def limit_gather(coros, limit):
    if limit <= 0:
        return await asyncio.gather(*coros, return_exceptions=True)
    semaphore = asyncio.Semaphore(limit)

    async def run(coro):
        async with semaphore:
            try:
                return await coro
            except Exception:
                return None

    return await asyncio.gather(*(run(c) for c in coros))