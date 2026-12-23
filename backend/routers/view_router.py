"""화면(View) 라우터: Jinja2 템플릿을 돌려준다.

데이터는 각 화면의 JS 가 Fetch API 로 /api/... 에서 가져온다.
page 는 static/js/common.js 의 names / ROUTES 키와 같아야 한다.
"""
from fastapi import APIRouter, Request

from backend.core.templates import templates

router = APIRouter(tags=["view"], include_in_schema=False)


def _page(request: Request, template: str, page: str, page_id=None):
    return templates.TemplateResponse(
        request, template, {"page": page, "page_id": page_id}
    )


# ----- 회원 -----
@router.get("/login")
def login(request: Request):
    return _page(request, "member/login.html", "login")


@router.get("/signup")
def signup(request: Request):
    return _page(request, "member/signup.html", "signup")


@router.get("/members")
def member_list(request: Request):
    # TODO: 로그인 기능 후 ROLE_CD 가 ADMIN 이 아니면 막기 (지금은 틀만)
    return _page(request, "member/member_list.html", "members")


# ----- 대시보드 -----
@router.get("/")
def dashboard(request: Request):
    return _page(request, "dashboard/index.html", "dashboard")


# ----- 이상탐지 -----
@router.get("/events")
def event_list(request: Request):
    return _page(request, "anomaly/event_list.html", "events")


@router.get("/events/{event_id}")
def event_detail(request: Request, event_id: int):
    return _page(request, "anomaly/event_detail.html", "event", event_id)


# ----- 비행 -----
@router.get("/flights")
def flight_list(request: Request):
    return _page(request, "flight/flight_list.html", "flights")


@router.get("/flights/{flight_id}")
def flight_report(request: Request, flight_id: str):
    return _page(request, "flight/flight_report.html", "report", flight_id)


# ----- 드론 -----
@router.get("/drones")
def drone_list(request: Request):
    return _page(request, "drone/drone_list.html", "drones")


@router.get("/drones/{drone_id}")
def drone_detail(request: Request, drone_id: str):
    return _page(request, "drone/drone_detail.html", "drone", drone_id)


# ----- 유지보수 -----
@router.get("/maintenance/request/{event_id}")
def maintenance_request(request: Request, event_id: int):
    return _page(request, "maintenance/request.html", "request", event_id)


@router.get("/maintenance/{maint_id}")
def maintenance_work(request: Request, maint_id: int):
    return _page(request, "maintenance/work.html", "work", maint_id)
