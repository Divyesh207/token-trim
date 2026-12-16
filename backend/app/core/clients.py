"""Client identity for rate limiting: a salted hash of the caller's IP. Raw IPs are never stored."""

import hashlib

from fastapi import Request

from app.core.config import get_settings


def client_ip(request: Request) -> str:
    """The caller's IP. On Vercel, x-forwarded-for is set by the platform (first entry = client)."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    real = request.headers.get("x-real-ip")
    if real:
        return real.strip()
    return request.client.host if request.client else "unknown"


def client_key(request: Request) -> str:
    salt = get_settings().ip_hash_salt
    return hashlib.sha256(f"{salt}:{client_ip(request)}".encode()).hexdigest()[:32]
