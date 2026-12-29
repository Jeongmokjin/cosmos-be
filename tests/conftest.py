import os

from sqlalchemy.engine import make_url

from app.config import settings

# app.db가 엔진을 만들기 전에 테스트 전용 DB로 바꾼다.
settings.database_url = (
    make_url(os.environ.get("TEST_DATABASE_URL", settings.database_url))
    .set(database=os.environ.get("TEST_DB", "cosmos_test"))
    .render_as_string(hide_password=False)
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import models  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def schema():
    assert engine.url.database.startswith("cosmos_test")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


@pytest.fixture
def client():
    with SessionLocal() as db:
        db.query(models.UnlockAttempt).delete()
        db.query(models.Section).delete()
        db.query(models.Planet).delete()
        db.commit()
    return TestClient(app)


@pytest.fixture
def payload():
    return {
        "name": "목진-1",
        "password": "secret-pw",
        "tagline": "3D 웹을 만듭니다",
        "appearance": {
            "kind": "rocky",
            "seed": 7,
            "radius": 1,
            "lowColor": "#4f6b3a",
            "midColor": "#8a7a52",
            "highColor": "#e8e4da",
            "seaColor": "#123a63",
            "seaLevel": 0.5,
            "relief": 0.5,
            "ice": 0.3,
            "craters": 0,
            "atmosphereColor": "#6fa8ff",
            "atmosphere": 0.6,
            "cloudColor": "#ffffff",
            "clouds": 0.5,
            "ring": False,
            "ringColor": "#cbb994",
            "ringSize": 0.5,
            "moons": 1,
        },
        "sections": [
            {
                "kind": "continent",
                "title": "기술",
                "body": "three.js",
                "link": "https://threejs.org",
            },
            {"kind": "stratum", "title": "대학", "period": "2022 ~", "body": "컴퓨터공학"},
        ],
    }
