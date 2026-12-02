"""Supabase JWT verification.

Checks signature, expiry, audience and issuer on every request. Asymmetric tokens
(ES256/RS256) are verified against the project's JWKS; legacy HS256 tokens against
SUPABASE_JWT_SECRET. Local dev tokens are accepted only when DEV_AUTH_ENABLED is on.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from functools import lru_cache

import jwt
from fastapi import Depends, Request

from .config import Settings, get_settings
from .errors import AppError


@dataclass(frozen=True)
class AuthUser:
    id: uuid.UUID
    email: str | None


def _unauthorized(message: str = "Sign in to continue") -> AppError:
    return AppError(401, "unauthorized", message)


@lru_cache(maxsize=4)
def _jwks_client(url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(url, cache_keys=True, lifespan=3600)


def decode_token(token: str, settings: Settings) -> dict:
    try:
        header = jwt.get_unverified_header(token)
        unverified = jwt.decode(token, options={"verify_signature": False})
    except jwt.PyJWTError as exc:
        raise _unauthorized("Invalid token") from exc

    alg = header.get("alg")
    common = {"audience": settings.jwt_audience, "options": {"require": ["exp", "sub", "aud", "iss"]}}
    try:
        if settings.dev_auth_enabled and unverified.get("iss") == settings.dev_jwt_issuer:
            return jwt.decode(token, settings.dev_jwt_secret, algorithms=["HS256"],
                              issuer=settings.dev_jwt_issuer, **common)
        if alg == "HS256":
            if not settings.supabase_jwt_secret:
                raise _unauthorized("Invalid token")
            return jwt.decode(token, settings.supabase_jwt_secret, algorithms=["HS256"],
                              issuer=settings.supabase_issuer, **common)
        if alg in ("ES256", "RS256") and settings.supabase_url:
            key = _jwks_client(f"{settings.supabase_issuer}/.well-known/jwks.json").get_signing_key_from_jwt(token)
            return jwt.decode(token, key.key, algorithms=[alg], issuer=settings.supabase_issuer, **common)
    except jwt.ExpiredSignatureError as exc:
        raise _unauthorized("Session expired, sign in again") from exc
    except jwt.PyJWTError as exc:
        raise _unauthorized("Invalid token") from exc
    raise _unauthorized("Invalid token")


def get_current_user(request: Request, settings: Settings = Depends(get_settings)) -> AuthUser:
    auth = request.headers.get("authorization", "")
    scheme, _, token = auth.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise _unauthorized()
    claims = decode_token(token, settings)
    try:
        user_id = uuid.UUID(claims["sub"])
    except (ValueError, KeyError) as exc:
        raise _unauthorized("Invalid token") from exc
    return AuthUser(id=user_id, email=claims.get("email"))


def issue_dev_token(email: str, settings: Settings, ttl_seconds: int = 7 * 24 * 3600) -> tuple[str, uuid.UUID]:
    """Dev-only: a Supabase-shaped token for local use without a Supabase project."""
    if not settings.dev_auth_enabled or settings.app_env == "production":
        raise AppError(404, "not_found", "Not found")
    user_id = uuid.uuid5(uuid.NAMESPACE_URL, f"studysync-dev:{email.lower()}")
    now = int(time.time())
    token = jwt.encode(
        {"sub": str(user_id), "email": email.lower(), "aud": settings.jwt_audience,
         "iss": settings.dev_jwt_issuer, "iat": now, "exp": now + ttl_seconds, "role": "authenticated"},
        settings.dev_jwt_secret, algorithm="HS256",
    )
    return token, user_id
