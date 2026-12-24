from fastapi import FastAPI
from app.core.exception_handlers import register_exception_handlers
from app.api.routes import api_router

app = FastAPI(title="Ordix - API")

register_exception_handlers(app)

app.include_router(api_router)