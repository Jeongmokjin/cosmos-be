from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    StringConstraints,
    TypeAdapter,
    model_validator,
)

from . import naming

MAX_PER_KIND = 8

Color = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]
Unit = Annotated[float, Field(ge=0, le=1)]
_http_url = TypeAdapter(HttpUrl)


def _check_link(value: str) -> str:
    # javascript: 같은 스킴이 href로 나가지 않도록 http(s)만 저장한다.
    if value:
        try:
            _http_url.validate_python(value)
        except ValueError:
            raise ValueError("링크는 http:// 또는 https:// 주소여야 합니다.") from None
    return value


def _check_name(value: str) -> str:
    if problem := naming.problem_with(value):
        raise ValueError(problem)
    return naming.normalize(value)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Appearance(Strict):
    kind: Literal["rocky", "gas"]
    seed: Annotated[int, Field(ge=0, le=9999)]
    radius: Annotated[float, Field(ge=0.5, le=2)]
    lowColor: Color
    midColor: Color
    highColor: Color
    seaColor: Color
    seaLevel: Unit
    relief: Unit
    ice: Unit
    craters: Unit
    atmosphereColor: Color
    atmosphere: Unit
    cloudColor: Color
    clouds: Unit
    ring: bool
    ringColor: Color
    ringSize: Unit
    moons: Annotated[int, Field(ge=0, le=4)]


class SectionBody(Strict):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, from_attributes=True)

    kind: Literal["continent", "stratum"]
    title: Annotated[str, StringConstraints(min_length=1, max_length=40)]
    period: Annotated[str, StringConstraints(max_length=40)] = ""
    body: Annotated[str, StringConstraints(max_length=2000)] = ""
    link: Annotated[str, StringConstraints(max_length=300), AfterValidator(_check_link)] = ""


class PlanetUpdate(Strict):
    tagline: Annotated[str, StringConstraints(max_length=80)] = ""
    appearance: Appearance
    sections: list[SectionBody] = []

    @model_validator(mode="after")
    def limit_sections(self):
        for kind, label in (("continent", "대륙"), ("stratum", "지층")):
            if sum(s.kind == kind for s in self.sections) > MAX_PER_KIND:
                raise ValueError(f"{label}은 {MAX_PER_KIND}개까지 만들 수 있습니다.")
        return self


class PlanetCreate(PlanetUpdate):
    name: Annotated[str, AfterValidator(_check_name)]
    # 비밀번호는 앞뒤 공백도 사용자가 입력한 그대로 둔다.
    password: Annotated[str, StringConstraints(min_length=6, max_length=72, strip_whitespace=False)]


class PlanetSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    tagline: str
    appearance: Appearance


class PlanetDetail(PlanetSummary):
    sections: list[SectionBody]


class PlanetPage(BaseModel):
    items: list[PlanetSummary]
    next_cursor: int | None


class EditToken(BaseModel):
    token: str


class PlanetCreated(BaseModel):
    planet: PlanetDetail
    token: str


class NameCheck(BaseModel):
    available: bool
    reason: str | None = None


class UnlockBody(BaseModel):
    password: Annotated[str, StringConstraints(max_length=72)]
