import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .accounts import router as accounts_router
from .approval import router as approval_router
from .auth import require
from .auth import router as auth_router
from .db import DB
from .prices import router as prices_router
from .pricing import calculate
from .quotes import router as quote_router
from .reconcile import router as reconcile_router
from .schemas import Calculation, Estimate
from .stock import router as stock_router

app = FastAPI(title="PanelCost", version="1.1.0")
origins = os.getenv("WEB_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(
    ","
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "detail": [{k: e[k] for k in ("loc", "msg", "type")} for e in exc.errors()]
        },
    )


@app.get("/health")
def health(db: DB):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.post(
    "/api/v1/quotes/preview", tags=["Báo giá"], dependencies=[require("quotes.write")]
)
def preview(data: Estimate) -> Calculation:
    return calculate(data)


@app.middleware("http")
async def check_origin(request: Request, call_next):
    origin = request.headers.get("origin")
    if (
        request.method == "POST"
        and origin
        and origin not in [*origins, str(request.base_url).rstrip("/")]
    ):
        return JSONResponse({"detail": "Nguồn yêu cầu không hợp lệ."}, status_code=403)
    return await call_next(request)


app.include_router(auth_router)
app.include_router(accounts_router)
app.include_router(stock_router)
app.include_router(reconcile_router)
app.include_router(approval_router)
app.include_router(quote_router)
app.include_router(prices_router)
