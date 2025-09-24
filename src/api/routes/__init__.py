
# Import all route blueprints
from .auth import auth_bp
from .knowledge import knowledge_bp
from .learning import learning_bp
from .user import user_bp

__all__ = ['auth_bp', 'knowledge_bp', 'learning_bp', 'user_bp']
