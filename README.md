# MAYDAY

BASiC 데이터셋과 머신러닝을 활용한 드론 이상탐지 및 관제 시스템.

## 구조
- frontend/: 웹 UI (React/Vite 초기 구성)
- backend/: FastAPI, API / Service / DAO / DTO
- ml/: scikit-learn 학습 및 추론
- database/: Oracle 스키마 및 데이터 적재
- data/: 로컬 데이터셋 (Git 제외)
- models/: 학습 모델 (Git 제외)
- docs/: 설계 및 인터페이스 명세
- tests/: 단위 및 통합 테스트

## 실행 (저장소 루트)
Python 3.11 권장.

```sh
python -m venv .venv
# Windows CMD: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --reload
```

API 문서: http://localhost:8000/docs
상태 확인: http://localhost:8000/api/health

Frontend (별도 터미널, Node.js 22 이상 권장):
```sh
cd frontend
npm install
npm run dev
```

DB 사용 전 루트의 .env.example을 .env로 복사하고 실제 접속 정보를 설정한다.
원본 데이터 및 모델 파일은 별도 전달하며 Git에 올리지 않는다.

## 협업
main에서 feature/<기능명> 브랜치를 생성하고 PR로 병합한다.
공통 API, DTO, DB 구조, ML 인터페이스 변경은 관련 담당자 검토 후 반영한다.
현재는 초기 skeleton이며 실제 DB 스키마, 센서 컬럼, ML 모델 및 업무 API는 미확정이다.
