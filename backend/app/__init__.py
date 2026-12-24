import os
from flask import Flask, jsonify, send_from_directory
from .config import CONFIG_MAP
from .extensions import db, jwt, cache, cors, limiter, check_redis_connection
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

    if env_name == "production":
        if "change-in-production" in app.config.get("SECRET_KEY", "") or "change-this" in app.config.get("SECRET_KEY", ""):
            app.logger.warning("SECURITY WARNING: Default SECRET_KEY is active in production mode.")
        if "change-in-production" in app.config.get("JWT_SECRET_KEY", "") or "change-this" in app.config.get("JWT_SECRET_KEY", ""):
            app.logger.warning("SECURITY WARNING: Default JWT_SECRET_KEY is active in production mode.")

    db.init_app(app)
    jwt.init_app(app)
    cache.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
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
    from .routes.admin import admin_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(goals_bp)
    app.register_blueprint(habits_bp)
    app.register_blueprint(journal_bp)
    app.register_blueprint(content_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(admin_bp)

    # JWT error handlers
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
        db.create_all()
        if app.config.get("AUTO_SEED"):
            seed_database()

    return app


def _is_api_request() -> bool:
    from flask import request

    return request.path.startswith("/api/")
