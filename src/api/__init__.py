"""
API module for the Recursive AI Teacher.

This module contains the REST API endpoints and web interface for the application.
"""

from flask import Flask
from flask_cors import CORS

from ..core.config import Config

# Initialize Flask application
def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Enable CORS
    CORS(app, resources={
        r"/*": {"origins": "*"}
    })
    
    # Register blueprints
    from .routes.auth import auth_bp
    from .routes.knowledge import knowledge_bp
    from .routes.learning import learning_bp
    from .routes.user import user_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(knowledge_bp, url_prefix='/api/knowledge')
    app.register_blueprint(learning_bp, url_prefix='/api/learning')
    app.register_blueprint(user_bp, url_prefix='/api/user')
    
    # Register error handlers
    from .middleware.error_handlers import register_error_handlers
    register_error_handlers(app)
    
    return app
