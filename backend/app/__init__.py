import os
from flask import Flask, jsonify, send_from_directory
from .config import CONFIG_MAP
from .extensions import db, migrate, jwt, cache, cors, limiter, check_redis_connection
from .celery_app import make_celery
from .seed import seed_database


def create_app(config_name: str | None = None) -> Flask:
    env_name = config_name or os.getenv("FLASK_ENV", "development")
    cfg_cls = CONFIG_MAP.get(env_name, CONFIG_MAP["development"])

    frontend_dist = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")
    )
    app = Flask(
        __name__,
        static_folder=frontend_dist if os.path.isdir(frontend_dist) else None,
        static_url_path="",
    )
    app.config.from_object(cfg_cls)

    # Optional error monitoring (Sentry free tier) when SENTRY_DSN is configured
    sentry_dsn = app.config.get("SENTRY_DSN")
    if sentry_dsn:
        try:
            import sentry_sdk
            from sentry_sdk.integrations.flask import FlaskIntegration

            sentry_sdk.init(
                dsn=sentry_dsn,
                integrations=[FlaskIntegration()],
                environment=env_name,
                traces_sample_rate=0.1,
            )
        except ImportError:
            pass

    if env_name == "production":
        secret_key = app.config.get("SECRET_KEY", "")
        jwt_secret = app.config.get("JWT_SECRET_KEY", "")
        insecure_markers = ("change-in-production", "change-this")
        if any(m in secret_key for m in insecure_markers) or len(secret_key) < 16:
            raise RuntimeError(
                "Refusing to start in production with default or weak SECRET_KEY. "
                "Set a strong random SECRET_KEY environment variable."
            )
        if any(m in jwt_secret for m in insecure_markers) or len(jwt_secret) < 16:
            raise RuntimeError(
                "Refusing to start in production with default or weak JWT_SECRET_KEY. "
                "Set a strong random JWT_SECRET_KEY environment variable."
            )

    # Request correlation IDs & structured JSON access logging in production
    import json as _json
    import logging
    import time
    import uuid
    from flask import g, request

    access_logger = logging.getLogger("sankalp.access")
    if not access_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        access_logger.addHandler(handler)
        access_logger.setLevel(logging.INFO)
        access_logger.propagate = False

    @app.before_request
    def _attach_request_context():
        g.req_start = time.perf_counter()
        g.request_id = (request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12])[:64]

    @app.after_request
    def _log_and_tag_response(response):
        import gzip as _gzip

        req_id = getattr(g, "request_id", None)
        if req_id:
            response.headers["X-Request-ID"] = req_id

        # Baseline defense-in-depth security headers on every response
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
        if env_name == "production":
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        if (
            request.path.startswith("/api/")
            and not request.path.startswith("/api/og/")
            and not request.path.startswith("/api/analytics/badge/")
            and request.path not in ("/api/docs", "/api/openapi.json", "/api/seo/sitemap.xml")
        ):
            response.headers.setdefault("X-Robots-Tag", "noindex, nofollow")

        # Long-lived caching for Vite fingerprinted assets
        if request.path.startswith("/assets/") and response.status_code == 200:
            response.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable")

        # Pure-stdlib gzip compression for faster mobile/API payloads
        accept_enc = request.headers.get("Accept-Encoding", "")
        if (
            "gzip" in accept_enc
            and "Content-Encoding" not in response.headers
            and not response.direct_passthrough
            and response.status_code == 200
            and response.mimetype in ("application/json", "text/plain", "text/html", "image/svg+xml", "text/calendar")
        ):
            data = response.get_data()
            if len(data) >= 1024:
                compressed = _gzip.compress(data, compresslevel=6)
                response.set_data(compressed)
                response.headers["Content-Encoding"] = "gzip"
                response.headers["Content-Length"] = str(len(compressed))
                response.headers.add("Vary", "Accept-Encoding")

        if env_name == "production" and request.path.startswith("/api/"):
            elapsed_ms = round((time.perf_counter() - getattr(g, "req_start", time.perf_counter())) * 1000, 1)
            access_logger.info(
                _json.dumps(
                    {
                        "event": "http_request",
                        "requestId": req_id,
                        "method": request.method,
                        "path": request.path,
                        "status": response.status_code,
                        "durationMs": elapsed_ms,
                    }
                )
            )
        return response

    # Automatically upgrade Flask-Caching (and limiter) to Redis when Redis is reachable
    if app.config.get("CACHE_TYPE") == "RedisCache" or os.getenv("USE_REDIS_CACHE") == "true":
        ok, _ = check_redis_connection(app.config["REDIS_URL"])
        if ok:
            app.config["CACHE_TYPE"] = "RedisCache"
            app.config["CACHE_REDIS_URL"] = app.config["REDIS_URL"]
            if not os.getenv("RATELIMIT_STORAGE_URI"):
                app.config["RATELIMIT_STORAGE_URI"] = app.config["REDIS_URL"]
        else:
            app.config["CACHE_TYPE"] = "SimpleCache"

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cache.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
        expose_headers=["X-Request-ID"],
    )
    limiter.init_app(app)

    # Initialize Celery with Flask app context
    make_celery(app)

    # Register blueprints
    from .routes.health import health_bp
    from .routes.auth import auth_bp
    from .routes.goals import goals_bp
    from .routes.habits import habits_bp
    from .routes.journal import journal_bp
    from .routes.content import content_bp
    from .routes.analytics import analytics_bp
    from .routes.focus import focus_bp
    from .routes.admin import admin_bp
    from .routes.ai import ai_bp
    from .routes.challenges import challenges_bp
    from .routes.sangha import sangha_bp
    from .routes.integrations import integrations_bp
    from .routes.rooms import rooms_bp
    from .routes.docs import docs_bp
    from .routes.billing import billing_bp
    from .routes.gurukul import gurukul_bp
    from .routes.events import events_bp
    from .routes.seo import seo_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(goals_bp)
    app.register_blueprint(habits_bp)
    app.register_blueprint(journal_bp)
    app.register_blueprint(content_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(focus_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(challenges_bp)
    app.register_blueprint(sangha_bp)
    app.register_blueprint(integrations_bp)
    app.register_blueprint(rooms_bp)
    app.register_blueprint(docs_bp)
    app.register_blueprint(billing_bp)
    app.register_blueprint(gurukul_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(seo_bp)

    # JWT blocklist & error handlers
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(_jwt_header, jwt_payload):
        jti = jwt_payload.get("jti")
        if not jti:
            return False
        if cache.get(f"revoked_jti_{jti}"):
            return True
        from .models import RevokedToken

        hit = RevokedToken.query.filter_by(jti=jti).first() is not None
        if hit:
            cache.set(f"revoked_jti_{jti}", True, timeout=3600)
        return hit

    @jwt.revoked_token_loader
    def revoked_token(_jwt_header, _jwt_payload):
        return jsonify({"error": "This session has been signed out. Please sign in again."}), 401

    @jwt.expired_token_loader
    def expired_token(_jwt_header, _jwt_payload):
        return jsonify({"error": "Session expired. Please sign in again."}), 401

    @jwt.invalid_token_loader
    def invalid_token(_err):
        return jsonify({"error": "Invalid authentication token."}), 401

    @jwt.unauthorized_loader
    def missing_token(_err):
        return jsonify({"error": "Authentication token required."}), 401

    # Global JSON error handlers for API routes
    @app.errorhandler(400)
    def bad_request(e):
        if _is_api_request():
            return jsonify({"error": getattr(e, "description", "Bad request.")}), 400
        return jsonify({"error": "Bad request."}), 400

    @app.errorhandler(404)
    def not_found(e):
        if _is_api_request():
            return jsonify({"error": "Resource not found."}), 404
        if app.static_folder and os.path.exists(os.path.join(app.static_folder, "index.html")):
            return send_from_directory(app.static_folder, "index.html")
        return jsonify({"error": "Not found."}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        if _is_api_request():
            return jsonify({"error": "Method not allowed for this endpoint."}), 405
        return jsonify({"error": "Method not allowed."}), 405

    @app.errorhandler(429)
    def rate_limited(e):
        return jsonify({"error": "Too many requests. Please slow down and try again shortly."}), 429

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()
        orig = getattr(e, "original_exception", e)
        access_logger.error(
            _json.dumps(
                {
                    "event": "http_500",
                    "requestId": getattr(g, "request_id", None),
                    "method": request.method,
                    "path": request.path,
                    "error": orig.__class__.__name__,
                }
            )
        )
        return jsonify({"error": "An internal server error occurred."}), 500

    # Serve built Vue SPA for production single-service hosting
    if app.static_folder:

        @app.route("/", defaults={"path": ""})
        @app.route("/<path:path>")
        def serve_spa(path: str):
            if path.startswith("api/"):
                return jsonify({"error": "API endpoint not found."}), 404
            full = os.path.join(app.static_folder, path)
            if path and os.path.exists(full) and os.path.isfile(full):
                return send_from_directory(app.static_folder, path)
            return send_from_directory(app.static_folder, "index.html")

    with app.app_context():
        if app.config.get("AUTO_CREATE_TABLES", True):
            db.create_all()
        if app.config.get("AUTO_SEED"):
            from sqlalchemy import inspect
            from .seed import ensure_default_challenges

            inspector = inspect(db.engine)
            if inspector.has_table("challenges"):
                ensure_default_challenges()
            if inspector.has_table("users"):
                seed_database()

    return app


def _is_api_request() -> bool:
    from flask import request

    return request.path.startswith("/api/")
