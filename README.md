# MAYDAY

BASiC 데이터셋과 머신러닝을 활용한 드론 이상탐지 및 관제 시스템.

## 구조
- backend/: FastAPI 서버
  - api/, service/, dao/, dto/: 업무 API 계층 (API → Service → DAO, DTO로 주고받음)
  - routers/: 화면 라우터 (Jinja2 템플릿 반환)
  - templates/: 화면 HTML (회원, 대시보드, 이상탐지, 비행, 드론, 유지보수)
  - static/: 공통 CSS / JS / 이미지
  - websocket/: 실시간 비행 데이터 전송
  - core/: 설정, DB 연결, 로그, 공통 상수·예외
- frontend/: React/Vite 초기 구성
- ml/: scikit-learn 전처리, 학습, 평가, 추론
- database/: Oracle 스키마, 인덱스, 초기 데이터, 데이터 적재 스크립트
- docs/: 설계 문서 (API, ERD, 테이블, 공통코드, ML 인터페이스, WebSocket 명세 등)
- data/: 로컬 데이터셋 (Git 제외)
- models/: 학습 모델 (Git 제외)

## 실행 (저장소 루트)
Python 3.11 이상 권장.

```sh
git clone git@github.com:hykim-king/MAYDAY.git
cd MAYDAY
python -m venv .venv
# Windows CMD: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --reload
```

| 주소 | 내용 |
|---|---|
| http://localhost:8000/ | 대시보드 화면 |
| http://localhost:8000/login | 로그인 화면 |
| http://localhost:8000/docs | API 문서 (Swagger) |
| http://localhost:8000/api/health | 서버 상태 확인 |

화면 주소: `/login`, `/signup`, `/members`, `/events`, `/flights`, `/drones`, `/maintenance/...`
각 화면은 HTML 틀만 서버에서 받고, 데이터는 JS가 `/api/...`에서 가져온다.

Frontend (React, 별도 터미널, Node.js 22 이상 권장):
```sh
cd frontend
npm install
npm run dev
```

## 환경 설정
DB 사용 전 루트의 `.env.example`을 `.env`로 복사하고 실제 접속 정보를 입력한다.
`.env`, 원본 데이터(`data/`), 모델 파일(`models/`)은 Git에 올리지 않고 별도로 전달한다.

## 협업
main에서 `feature/<기능명>` 브랜치를 만들어 작업하고 PR로 병합한다.
공통 API, DTO, DB 구조, ML 인터페이스 변경은 관련 담당자 검토 후 반영한다.
DB 컬럼명은 BASiC 원본 컬럼명을 그대로 사용한다.
