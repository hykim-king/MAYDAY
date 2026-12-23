# 시스템 아키텍처 (초안)

Frontend → FastAPI API / WebSocket → Service → DAO → Oracle DB.
Service는 ML 추론 모듈도 호출한다. 학습 데이터와 모델 파일은 DB와 분리한다.
