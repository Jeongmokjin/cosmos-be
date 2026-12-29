# cosmos-be

나를 소개하는 행성을 만들어 우주에 띄우는 웹 서비스 **cosmos**의 API 서버입니다. 화면은 [cosmos-fe](https://github.com/Jeongmokjin/cosmos-fe)에 있습니다.

**서비스 주소**: https://cosmos-planet.vercel.app

## 주요 기능

- **행성 관리**: 행성의 모습과 자기소개를 만들고, 보고, 고치고, 지웁니다.
- **이름이 곧 주소**: 한글, 영문, 숫자, 하이픈을 쓸 수 있습니다. 한글 표기 방식(NFC/NFD)이나 대소문자만 다른 이름은 같은 이름으로 봅니다.
- **행성별 비밀번호**: 가입 없이 비밀번호로 주인을 확인하고, 1시간 동안 쓸 수 있는 편집 토큰을 발급합니다. 비밀번호는 Argon2로 해시해 저장하며, 5번 틀리면 1분 동안 막습니다.
- **입력 검증**: 색, 수치 범위, 항목 수, 링크 형식을 저장하기 전에 확인합니다.
- **목록 조회**: 우주에 있는 행성을 커서 방식으로 나누어 보냅니다.

## 프로젝트 구성

Python · FastAPI · SQLAlchemy · Alembic · MySQL 8.4 (Docker) · pytest

```mermaid
flowchart LR
    FE[cosmos-fe] -->|/api| API[FastAPI]
    API --> Check[Pydantic 검증]
    API --> Auth[비밀번호·편집 토큰]
    API --> ORM[SQLAlchemy] --> DB[(MySQL)]
```

```text
app/
├─ main.py        API 경로와 오류 응답
├─ schemas.py     요청·응답 형식과 검증 규칙
├─ models.py      테이블 정의
├─ naming.py      행성 이름 규칙과 예약어
├─ security.py    비밀번호 해시, 편집 토큰, 시도 횟수 제한
├─ db.py          DB 연결
└─ config.py      환경 변수
migrations/       DB 스키마 변경 이력 (Alembic)
tests/            API 테스트
scripts/          성능 측정용 테스트 데이터
docker/           DB 초기 설정
```

## 데이터 구조

```mermaid
erDiagram
    planets ||--o{ sections : "자기소개"
    planets {
        int id PK
        string name "화면에 보이는 이름"
        string name_key UK "비교용으로 정규화한 이름"
        string password_hash
        string tagline "한 줄 소개"
        json appearance "크기, 색, 환경"
        datetime created_at
        datetime updated_at
    }
    sections {
        int id PK
        int planet_id FK
        string kind "continent 또는 stratum"
        int position "순서"
        string title
        string period "기간"
        text body
        string link
    }
```

## API

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| GET | `/api/planets?cursor=&limit=` | 우주에 있는 행성 목록 |
| POST | `/api/planets` | 행성 만들기 |
| GET | `/api/planets/{name}` | 행성과 자기소개 보기 |
| PUT, DELETE | `/api/planets/{name}` | 수정·삭제 (편집 토큰 필요) |
| POST | `/api/planets/{name}/unlock` | 비밀번호로 편집 토큰 발급 |
| GET | `/api/names/{name}` | 이름을 쓸 수 있는지 확인 |
| GET | `/api/health` | 서버와 DB 상태 확인 |

서버를 실행하면 http://localhost:8000/api/docs 에서 자세한 형식을 볼 수 있습니다.

## 실행

Python 3.11 이상과 Docker가 필요합니다. (PowerShell 기준)

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
Copy-Item .env.example .env      # 비밀번호와 SECRET_KEY를 바꿔 주세요
docker compose up -d --wait
.venv\Scripts\alembic upgrade head
.venv\Scripts\uvicorn app.main:app --reload
```

테스트는 `.venv\Scripts\python -m pytest`로 실행하며, 개발 DB와 분리된 `cosmos_test`를 사용합니다.

## 배포

Vercel(도쿄 리전)에서 실행하고, MySQL과 호환되는 TiDB Cloud에 저장합니다. 화면 주소의 `/api` 요청이 이 서버로 전달됩니다.

| 환경 변수 | 설명 |
| --- | --- |
| `DATABASE_URL` | DB 접속 주소 |
| `DATABASE_TLS` | 외부 DB에 TLS로 접속하려면 `true` |
| `SECRET_KEY` | 편집 토큰 서명 키 (32자 이상) |

```powershell
vercel deploy --prod
```
