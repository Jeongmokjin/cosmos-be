# cosmos-be

자기소개를 행성으로 만드는 서비스 **cosmos**의 API 서버입니다. 화면은 [cosmos-fe](https://github.com/Jeongmokjin/cosmos-fe)에 있습니다.

Python · FastAPI · SQLAlchemy · Alembic · MySQL 8.4(Docker)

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

- API 문서: http://localhost:8000/api/docs
- 테스트: `.venv\Scripts\python -m pytest` (개발 DB와 분리된 `cosmos_test`를 사용)

## API

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| GET | `/api/planets?cursor=&limit=` | 우주에 있는 행성 목록 |
| POST | `/api/planets` | 행성 만들기 |
| GET | `/api/planets/{name}` | 행성과 자기소개 보기 |
| PUT, DELETE | `/api/planets/{name}` | 수정·삭제 (편집 토큰 필요) |
| POST | `/api/planets/{name}/unlock` | 비밀번호로 편집 토큰 발급 |
| GET | `/api/names/{name}` | 이름을 쓸 수 있는지 확인 |

설계 결정과 문제 해결 기록은 [docs/PORTFOLIO.md](docs/PORTFOLIO.md)에 있습니다.
