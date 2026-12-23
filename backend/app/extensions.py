from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_caching import Cache
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import redis as redis_lib

db = SQLAlchemy()
jwt = JWTManager()
cache = Cache()
cors = CORS()
limiter = Limiter(key_func=get_remote_address, storage_uri="memory://")


def check_redis_connection(redis_url: str, timeout: float = 0.6) -> tuple[bool, str]:
    """Non-blocking probe to verify whether Redis is reachable."""
    try:
        client = redis_lib.from_url(
            redis_url, socket_connect_timeout=timeout, socket_timeout=timeout
        )
        client.ping()
        return True, "connected"
    except Exception as exc:
        return False, f"unavailable ({exc.__class__.__name__})"
