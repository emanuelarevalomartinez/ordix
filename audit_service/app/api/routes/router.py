from fastapi import APIRouter

# from app.api.routes.audit import router as audit_router

api_router = APIRouter(prefix="/api/v1")
# api_router.include_router(audit_router)