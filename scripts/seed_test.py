"""성능 측정용 행성을 테스트 DB(cosmos_test)에만 채운다. 사용: python -m scripts.seed_test 1000"""

import random
import sys

from sqlalchemy import insert
from sqlalchemy.engine import make_url

from app import naming
from app.config import settings

settings.database_url = (
    make_url(settings.database_url)
    .set(database="cosmos_test")
    .render_as_string(hide_password=False)
)

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.models import Planet  # noqa: E402


def color(rng):
    return f"#{rng.randrange(0x303030, 0xFFFFFF):06x}"


def row(i, rng):
    colors = ("lowColor", "midColor", "highColor", "seaColor", "atmosphereColor", "cloudColor")
    units = ("seaLevel", "relief", "ice", "craters", "atmosphere", "clouds", "ringSize")
    look = {k: color(rng) for k in (*colors, "ringColor")}
    look |= {k: round(rng.random(), 2) for k in units}
    look |= {
        "kind": rng.choice(["rocky", "gas"]),
        "seed": rng.randrange(10000),
        "radius": round(rng.uniform(0.5, 2), 2),
        "ring": rng.random() < 0.2,
        "moons": rng.randrange(5),
    }
    name = f"시험별{i}"
    return {
        "name": name,
        "name_key": naming.key_of(name),
        "password_hash": "!",
        "tagline": "",
        "appearance": look,
    }


if __name__ == "__main__":
    rng = random.Random(1)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        db.execute(insert(Planet), [row(i, rng) for i in range(int(sys.argv[1]))])
        db.commit()
