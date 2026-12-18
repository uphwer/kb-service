import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.errors import AppError
from app.producer import lifespan
from app.routers import pages, spaces

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(title="База знаний", lifespan=lifespan)


@app.exception_handler(AppError)
def handle_app_error(request: Request, exc: AppError):
    logging.getLogger("app").warning("%s %s: %s", request.method, request.url.path, exc)
    return JSONResponse({"detail": str(exc)}, status_code=exc.status_code)


app.include_router(spaces.router)
app.include_router(pages.router)
# Сначала регистрируем адреса API, затем подключаем сайт.
app.mount("/", StaticFiles(directory=Path(__file__).parent.parent / "static", html=True), name="static")
