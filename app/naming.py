"""행성 이름은 곧 URL 경로다. 같은 주소로 보이는 이름은 하나만 존재해야 한다."""

import re
import unicodedata

MAX_LENGTH = 20
PATTERN = re.compile(r"[가-힣A-Za-z0-9]+(?:-[가-힣A-Za-z0-9]+)*")

# 프론트엔드 라우트나 서버 경로와 겹치는 이름
RESERVED = frozenset({"api", "assets", "create", "docs", "edit", "health", "src", "public"})


def normalize(raw: str) -> str:
    """macOS 등에서 자모가 분리된(NFD) 한글이 와도 같은 이름으로 취급한다."""
    return unicodedata.normalize("NFC", raw).strip()


def key_of(raw: str) -> str:
    return normalize(raw).lower()


def problem_with(raw: str) -> str | None:
    name = normalize(raw)
    if not name:
        return "행성 이름을 입력해 주세요."
    if len(name) > MAX_LENGTH:
        return f"행성 이름은 {MAX_LENGTH}자까지 쓸 수 있습니다."
    if not PATTERN.fullmatch(name):
        return "한글, 영문, 숫자와 단어 사이의 하이픈(-)만 쓸 수 있습니다."
    if key_of(name) in RESERVED:
        return "서비스에서 사용하는 주소라 쓸 수 없는 이름입니다."
    return None
