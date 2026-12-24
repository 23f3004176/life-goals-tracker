from flask import Blueprint, jsonify, current_app
from sqlalchemy import text
from ..extensions import db, check_redis_connection

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.get("/health")
def health_check():
    db_status = "healthy"
    try:
        db.session.execute(text("SELECT 1"))
    except Exception as exc:
        db_status = f"error: {exc.__class__.__name__}"

    redis_ok, redis_msg = check_redis_connection(current_app.config["REDIS_URL"])
    celery_mode = (
        "eager"
        if current_app.config.get("CELERY_TASK_ALWAYS_EAGER")
        else ("redis-broker" if redis_ok else "sync-fallback")
    )

    status_code = 200 if db_status == "healthy" else 503
    return (
        jsonify(
            {
                "status": "ok" if db_status == "healthy" else "degraded",
                "app": current_app.config["APP_NAME"],
                "features": {
                    "demoEnabled": current_app.config.get("ENABLE_DEMO_LOGIN", True),
                },
                "stack": {
                    "frontend": "Vue 3 + Vite + Pinia",
                    "backend": "Python + Flask + SQLAlchemy",
                    "database": current_app.config["SQLALCHEMY_DATABASE_URI"].split("://")[0],
                    "cache": current_app.config["CACHE_TYPE"],
                    "redis": redis_msg,
                    "celery": celery_mode,
                },
                "services": {
                    "database": db_status,
                    "redis": "connected" if redis_ok else "fallback",
                    "celery": celery_mode,
                },
            }
        ),
        status_code,
    )
