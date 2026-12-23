from pathlib import Path

from fastapi.templating import Jinja2Templates

# backend/templates 폴더 (실행 위치와 상관없이 이 파일 기준으로 찾음)
TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "templates"
templates = Jinja2Templates(directory=TEMPLATE_DIR)
