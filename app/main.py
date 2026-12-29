from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from . import naming, schemas, security
from .config import settings
from .db import get_db
from .models import Planet, Section

app = FastAPI(title="cosmos API", docs_url="/api/docs", openapi_url="/api/openapi.json")

Db = Annotated[Session, Depends(get_db)]
Bearer = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]


@app.exception_handler(RequestValidationError)
def validation_error(_: Request, exc: RequestValidationError):
    """기본 응답은 입력값(비밀번호 포함)을 그대로 돌려주므로 위치와 메시지만 남긴다."""
    errors = [
        {
            "field": ".".join(map(str, e["loc"][1:])),
            "message": e["msg"].removeprefix("Value error, "),
        }
        for e in exc.errors()
    ]
    return JSONResponse({"detail": errors[0]["message"], "errors": errors}, status_code=422)


def find_planet(name: str, db: Db) -> Planet:
    planet = db.scalar(
        select(Planet)
        .where(Planet.name_key == naming.key_of(name))
        .options(selectinload(Planet.sections))
    )
    if planet is None:
        raise HTTPException(404, "이 이름의 행성을 찾을 수 없습니다.")
    return planet


Found = Annotated[Planet, Depends(find_planet)]


def owned_planet(planet: Found, credentials: Bearer) -> Planet:
    if credentials is None or not security.token_allows(credentials.credentials, planet.id):
        raise HTTPException(401, "행성 비밀번호를 다시 입력해 주세요.")
    return planet


Owned = Annotated[Planet, Depends(owned_planet)]


def to_sections(items: list[schemas.SectionBody]) -> list[Section]:
    return [Section(position=i, **item.model_dump()) for i, item in enumerate(items)]


@app.get("/api/health")
def health(db: Db):
    db.execute(text("select 1"))
    return {"status": "ok"}


@app.get("/api/planets", response_model=schemas.PlanetPage)
def list_planets(
    db: Db,
    cursor: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 200,
):
    rows = db.scalars(
        select(Planet).where(Planet.id > cursor).order_by(Planet.id).limit(limit + 1)
    ).all()
    items = rows[:limit]
    return {"items": items, "next_cursor": items[-1].id if len(rows) > limit else None}


@app.get("/api/names/{name}", response_model=schemas.NameCheck)
def check_name(name: str, db: Db):
    if problem := naming.problem_with(name):
        return {"available": False, "reason": problem}
    if db.scalar(select(Planet.id).where(Planet.name_key == naming.key_of(name))):
        return {"available": False, "reason": "이미 우주에 있는 이름입니다."}
    return {"available": True}


@app.post("/api/planets", response_model=schemas.PlanetCreated, status_code=201)
def create_planet(body: schemas.PlanetCreate, db: Db):
    planet = Planet(
        name=body.name,
        name_key=naming.key_of(body.name),
        password_hash=security.hash_password(body.password),
        tagline=body.tagline,
        appearance=body.appearance.model_dump(),
        sections=to_sections(body.sections),
    )
    db.add(planet)
    try:
        db.commit()
    except IntegrityError:
        # 이름 확인과 저장 사이에 다른 요청이 먼저 저장한 경우까지 유니크 인덱스가 막는다.
        db.rollback()
        raise HTTPException(409, "이미 우주에 있는 이름입니다.") from None
    return {"planet": planet, "token": security.issue_edit_token(planet.id)}


@app.get("/api/planets/{name}", response_model=schemas.PlanetDetail)
def read_planet(planet: Found):
    return planet


def client_address(request: Request) -> str:
    # Vercel이 직접 채우는 헤더라 접속자가 꾸며 낼 수 없다. 로컬에서는 연결 주소를 쓴다.
    forwarded = request.headers.get("x-vercel-forwarded-for") if settings.on_vercel else None
    host = request.client.host if request.client else ""
    return (forwarded or host).split(",")[0].strip()[:64]


@app.post("/api/planets/{name}/unlock", response_model=schemas.EditToken)
def unlock_planet(planet: Found, body: schemas.UnlockBody, request: Request, db: Db):
    client = client_address(request)
    if not security.try_unlock(db, planet.id, client):
        raise HTTPException(429, "비밀번호를 여러 번 틀렸습니다. 1분 뒤에 다시 시도해 주세요.")
    if not security.password_matches(planet.password_hash, body.password):
        raise HTTPException(403, "비밀번호가 맞지 않습니다.")
    security.forget_attempts(db, planet.id, client)
    return {"token": security.issue_edit_token(planet.id)}


@app.put("/api/planets/{name}", response_model=schemas.PlanetDetail)
def update_planet(planet: Owned, body: schemas.PlanetUpdate, db: Db):
    planet.tagline = body.tagline
    planet.appearance = body.appearance.model_dump()
    planet.sections = to_sections(body.sections)
    db.commit()
    return planet


@app.delete("/api/planets/{name}", status_code=204)
def delete_planet(planet: Owned, db: Db):
    db.delete(planet)
    db.commit()
    return Response(status_code=204)
