"""Secure speech WebSockets; retry only the opening handshake, never audio."""
import asyncio
from contextlib import asynccontextmanager
import logging
import ipaddress
import os
import ssl
import time
from urllib.parse import urlsplit

import websockets

logger = logging.getLogger(__name__)


def connection_options(endpoint):
    mode = os.environ.get("DOUBAO_SPEECH_TLS", "1.2").strip()
    if mode not in {"1.2", "auto"}:
        raise ValueError("DOUBAO_SPEECH_TLS must be 1.2 or auto")
    address = urlsplit(endpoint)
    if address.scheme == 'ws':
        loopback = address.hostname == 'localhost'
        try:
            loopback = loopback or ipaddress.ip_address(address.hostname).is_loopback
        except ValueError:
            pass
        if loopback:
            return {}  # Local protocol simulator only; no public plaintext.
    if address.scheme != 'wss':
        raise ValueError("Speech endpoints require wss:// (ws only on loopback)")
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    if mode == "1.2":
        context.maximum_version = ssl.TLSVersion.TLSv1_2
    return {"ssl": context}


def retryable(error):
    if isinstance(error, ssl.SSLCertVerificationError):
        return False
    response = getattr(error, "response", None)
    status = getattr(response, "status_code", None)
    if status is not None:
        return status in {502, 503, 504}
    return isinstance(error, (OSError, EOFError, asyncio.TimeoutError))


async def _open(factory):
    retries = int(os.environ.get("DOUBAO_SPEECH_CONNECT_RETRIES", "2"))
    if not 0 <= retries <= 3:
        raise ValueError("DOUBAO_SPEECH_CONNECT_RETRIES must be 0..3")
    deadline = time.monotonic() + 15
    for attempt in range(retries + 1):
        try:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise asyncio.TimeoutError('speech handshake budget exhausted')
            return await asyncio.wait_for(factory(), timeout=remaining)
        except Exception as error:
            if attempt >= retries or not retryable(error) or time.monotonic() >= deadline:
                raise
            # Do not log headers, keys, endpoint query strings or server bodies.
            logger.warning("语音握手暂时失败 type=%s；第%d次有界重连",
                           type(error).__name__, attempt + 1)
            await asyncio.sleep(min(2.0, 0.5 * 2 ** attempt, max(0, deadline - time.monotonic())))


async def connect_speech(endpoint, **kwargs):
    kwargs.update(connection_options(endpoint))
    return await _open(lambda: websockets.connect(endpoint, **kwargs))


@asynccontextmanager
async def speech_session(endpoint, **kwargs):
    kwargs.update(connection_options(endpoint))

    async def enter():
        manager = websockets.connect(endpoint, **kwargs)
        socket = await manager.__aenter__()
        return manager, socket

    manager, socket = await _open(enter)
    try:
        yield socket
    finally:
        await manager.__aexit__(None, None, None)
