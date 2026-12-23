from app.core.database import get_db

# Re-exportar para que los routers lo importen
__all__ = ["get_db"]