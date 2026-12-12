from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.core.database import create_tables, engine
from app.core.exceptions import AppException
from app.routers import ai, auth, checkins, dashboard, habits, health, insights, journal, tags, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    yield
    await engine.dispose()


app = FastAPI(title="SanKalp API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "error": {"code": code, "message": message}},
    )


@app.exception_handler(AppException)
async def handle_app_exception(request: Request, exc: AppException):
    return error_response(exc.status_code, exc.code, exc.message)


@app.exception_handler(Exception)
async def handle_unexpected(request: Request, exc: Exception):
    return error_response(500, "INTERNAL_ERROR", "An unexpected error occurred")


for module in (health, auth, users, checkins, journal, tags, habits, dashboard, insights, ai):
    app.include_router(module.router, prefix="/api/v1")
