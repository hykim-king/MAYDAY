from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api import dataset_api
from backend.core.config import FRONTEND_ORIGIN
from backend.routers import view_router

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="MAYDAY")
app.add_middleware(CORSMiddleware, allow_origins=[FRONTEND_ORIGIN],
                   allow_methods=["*"], allow_headers=["*"])

# View: 정적 파일(CSS/JS/이미지) + 화면 라우터(Jinja2 템플릿)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.include_router(view_router.router)

# API 라우터
app.include_router(dataset_api.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
