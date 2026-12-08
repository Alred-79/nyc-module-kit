import hashlib
import re
import secrets

import jwt
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

Bearer = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]


class Identity:
    def __init__(self, mode, store, region, pool, client_id):
        self.mode = mode
        self.store = store
        self.client_id = client_id
        if mode == "live":
            if not pool or not re.fullmatch(r"[\w-]+_[a-zA-Z0-9]+", pool) or not client_id:
                raise RuntimeError("Configure Cognito pool and app client for live mode")
            self.issuer = f"https://cognito-idp.{region}.amazonaws.com/{pool}"
            self.keys = jwt.PyJWKClient(self.issuer + "/.well-known/jwks.json", timeout=5)

    def demo_session(self):
        if self.mode not in ("fixture", "local"):
            raise HTTPException(404)
        secret = secrets.token_urlsafe(32)
        digest = hashlib.sha256(secret.encode()).hexdigest()
        self.store.put("demo-sessions", digest, {"active": True}, 0)
        return {"mode": "live" if self.mode == "local" else "fixture", "access_token": secret}

    def __call__(self, credentials: Bearer) -> str:
        token = credentials.credentials if credentials else ""
        denied = HTTPException(401, "A valid sign-in is required", headers={"WWW-Authenticate": "Bearer"})
        if not token or len(token) > 10000:
            raise denied
        if self.mode in ("fixture", "local"):
            digest = hashlib.sha256(token.encode()).hexdigest()
            if not self.store.get("demo-sessions", digest)[1]:
                raise denied
            return "user#" + digest
        try:
            key = self.keys.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token, key, algorithms=["RS256"], issuer=self.issuer,
                options={"verify_aud": False, "require": ["exp", "iat", "sub", "token_use", "client_id"]},
            )
            if claims["client_id"] != self.client_id or claims["token_use"] != "access" or not claims["sub"]:
                raise denied
            return "user#" + claims["sub"]
        except jwt.PyJWKClientConnectionError:
            raise HTTPException(503, "Sign-in verification temporarily unavailable") from None
        except jwt.PyJWTError:
            raise denied from None
