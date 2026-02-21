import asyncio
import time
from typing import Any

import httpx
from fastapi import HTTPException, status
from jose import JWTError, jwt

from multi_agent.config import Settings


class OIDCAuthenticator:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._jwks: dict[str, Any] | None = None
        self._jwks_loaded_at: float = 0
        self._lock = asyncio.Lock()

    async def validate_access_token(self, token: str) -> dict[str, Any]:
        if not token:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token.")

        unverified_header = self._get_unverified_header(token)
        kid = unverified_header.get("kid")
        if not kid:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token missing kid header.")

        jwks = await self._get_jwks()
        key = self._find_jwk(jwks, kid)
        if key is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No matching JWKS key for token kid.")

        decode_kwargs: dict[str, Any] = {
            "algorithms": self._settings.oidc_algorithms_list,
            "issuer": self._settings.oidc_issuer,
            "options": {
                "verify_aud": bool(self._settings.oidc_audience),
                # Access token validation for API auth does not require OIDC at_hash checks.
                "verify_at_hash": False,
            },
        }
        if self._settings.oidc_audience:
            decode_kwargs["audience"] = self._settings.oidc_audience

        try:
            claims = jwt.decode(token, key, **decode_kwargs)
        except JWTError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Token validation failed: {exc}") from exc

        if "sub" not in claims:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token missing sub claim.")
        return claims

    def _get_unverified_header(self, token: str) -> dict[str, Any]:
        try:
            return jwt.get_unverified_header(token)
        except JWTError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid token header: {exc}") from exc

    async def _get_jwks(self) -> dict[str, Any]:
        now = time.time()
        ttl = self._settings.oidc_jwks_cache_ttl_seconds
        if self._jwks and (now - self._jwks_loaded_at) < ttl:
            return self._jwks

        async with self._lock:
            now = time.time()
            if self._jwks and (now - self._jwks_loaded_at) < ttl:
                return self._jwks

            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    response = await client.get(self._settings.oidc_jwks_url)
                    response.raise_for_status()
                    data = response.json()
            except httpx.HTTPError as exc:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=f"Unable to fetch JWKS from local OIDC provider: {exc}",
                ) from exc

            if "keys" not in data or not isinstance(data["keys"], list):
                raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Invalid JWKS payload.")

            self._jwks = data
            self._jwks_loaded_at = time.time()
            return data

    @staticmethod
    def _find_jwk(jwks: dict[str, Any], kid: str) -> dict[str, Any] | None:
        for key in jwks.get("keys", []):
            if key.get("kid") == kid:
                return key
        return None
