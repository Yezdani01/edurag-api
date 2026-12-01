import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt

ALGORITHM = "HS256"
ISSUER = "edurag-api"


def password_hash(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1)
    return f"{salt}:{digest.hex()}"


DUMMY_HASH = password_hash(secrets.token_hex(32))


def verify_password(password: str, stored_hash: str) -> bool:
    salt = stored_hash.split(":", 1)[0]
    return hmac.compare_digest(password_hash(password, salt), stored_hash)


def issue_token(user_id: int, secret: str) -> str:
    now = datetime.now(timezone.utc)
    claims = {"sub": str(user_id), "iss": ISSUER, "iat": now, "exp": now + timedelta(hours=1)}
    return jwt.encode(claims, secret, algorithm=ALGORITHM)


def token_user_id(token: str, secret: str) -> int:
    claims = jwt.decode(
        token, secret, algorithms=[ALGORITHM], issuer=ISSUER,
        options={"require": ["sub", "iss", "iat", "exp"]},
    )
    return int(claims["sub"])
