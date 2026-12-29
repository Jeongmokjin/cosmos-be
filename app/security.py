from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from .config import settings
from .models import UnlockAttempt

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def password_matches(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def issue_edit_token(planet_id: int) -> str:
    expires = datetime.now(UTC) + timedelta(minutes=settings.edit_token_minutes)
    return jwt.encode(
        {"sub": str(planet_id), "exp": expires}, settings.secret_key, algorithm="HS256"
    )


def token_allows(token: str, planet_id: int) -> bool:
    try:
        claims = jwt.decode(
            token,
            settings.secret_key,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        return False
    return claims["sub"] == str(planet_id)


ATTEMPT_LIMIT = 5

# MySQL은 왼쪽부터 대입하므로, 이전 window_start를 읽는 count를 먼저 계산해야 한다.
_count_attempt = text("""
    INSERT INTO unlock_attempts (planet_id, client, count, window_start)
    VALUES (:planet_id, :client, 1, NOW())
    ON DUPLICATE KEY UPDATE
        count = IF(window_start < NOW() - INTERVAL 1 MINUTE, 1, count + 1),
        window_start = IF(window_start < NOW() - INTERVAL 1 MINUTE, NOW(), window_start)
""")
_forget_old = text(
    "DELETE FROM unlock_attempts WHERE window_start < NOW() - INTERVAL 1 DAY LIMIT 50"
)


def try_unlock(db: Session, planet_id: int, client: str) -> bool:
    """해시 검증 전에 횟수를 먼저 차감해 동시 요청으로 제한을 넘지 못하게 한다."""
    db.execute(_count_attempt, {"planet_id": planet_id, "client": client})
    count = db.scalar(
        select(UnlockAttempt.count).where(
            UnlockAttempt.planet_id == planet_id, UnlockAttempt.client == client
        )
    )
    db.commit()
    return count <= ATTEMPT_LIMIT


def forget_attempts(db: Session, planet_id: int, client: str) -> None:
    db.execute(
        delete(UnlockAttempt).where(
            UnlockAttempt.planet_id == planet_id, UnlockAttempt.client == client
        )
    )
    db.execute(_forget_old)
    db.commit()
