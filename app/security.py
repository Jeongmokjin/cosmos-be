import threading
import time
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from .config import settings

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


class AttemptLimiter:
    """(행성, IP)별 비밀번호 실패 횟수 제한.

    메모리에만 저장하므로 서버 프로세스를 여러 개 띄우면 Redis 같은 공유 저장소가 필요하다.
    """

    def __init__(self, limit: int = 5, window: float = 60, max_keys: int = 10_000):
        self.limit, self.window, self.max_keys = limit, window, max_keys
        self._attempts: dict[tuple, list[float]] = {}
        self._lock = threading.Lock()

    def try_acquire(self, key: tuple) -> bool:
        """해시 검증 전에 횟수를 먼저 차감해 동시 요청으로 제한을 넘지 못하게 한다."""
        now = time.monotonic()
        with self._lock:
            recent = [t for t in self._attempts.get(key, []) if now - t < self.window]
            if len(recent) >= self.limit:
                self._attempts[key] = recent
                return False
            if key not in self._attempts and len(self._attempts) >= self.max_keys:
                self._attempts.pop(next(iter(self._attempts)))
            self._attempts[key] = [*recent, now]
            return True

    def reset(self, key: tuple) -> None:
        with self._lock:
            self._attempts.pop(key, None)


unlock_limiter = AttemptLimiter()
