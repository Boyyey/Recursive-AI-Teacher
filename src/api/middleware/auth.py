

from functools import wraps
from typing import Callable, Optional, Any, Dict, Union
import jwt
from datetime import datetime, timedelta

from flask import request, g, current_app
from werkzeug.exceptions import Unauthorized, Forbidden

from ....core.models.user import User, UserRole
from ....core.config import Config


def generate_jwt_token(user_id: str, roles: list = None, expires_in: int = 3600) -> str:
    """Generate a JWT token for the given user.
    
    Args:
        user_id: The ID of the user.
        roles: List of user roles.
        expires_in: Token expiration time in seconds.
        
    Returns:
        str: A JWT token string.
    """
    if roles is None:
        roles = [UserRole.LEARNER.value]
    
    payload = {
        'sub': user_id,
        'roles': roles,
        'iat': datetime.utcnow(),
        'exp': datetime.utcnow() + timedelta(seconds=expires_in)
    }
    
    return jwt.encode(
        payload,
        Config.SECRET_KEY,
        algorithm='HS256'
    )


def decode_jwt_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT token.
    
    Args:
        token: The JWT token to decode.
        
    Returns:
        Dict containing the token payload if valid.
        
    Raises:
        jwt.ExpiredSignatureError: If the token has expired.
        jwt.InvalidTokenError: If the token is invalid.
    """
    try:
        payload = jwt.decode(
            token,
            Config.SECRET_KEY,
            algorithms=['HS256'],
            options={'verify_exp': True}
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise Unauthorized('Token has expired')
    except jwt.InvalidTokenError as e:
        raise Unauthorized(f'Invalid token: {str(e)}')


def get_current_user() -> Optional[User]:
    """Get the current authenticated user from the request.
    
    Returns:
        User: The authenticated user or None if not authenticated.
    """
    if hasattr(g, 'current_user'):
        return g.current_user
    
    # Get the token from the Authorization header
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return None
    
    token = auth_header.split(' ')[1]
    try:
        payload = decode_jwt_token(token)
        user_id = payload['sub']
        
        # In a real application, you would fetch the user from the database
        # For now, we'll return a mock user
        user = User(
            id=user_id,
            username=f"user_{user_id[:8]}",
            email=f"user_{user_id[:8]}@example.com",
            role=UserRole(payload['roles'][0]) if payload.get('roles') else UserRole.LEARNER
        )
        
        g.current_user = user
        return user
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None


def auth_required(roles: list = None):
    """Decorator to require authentication for a route.
    
    Args:
        roles: List of required roles. If None, any authenticated user can access.
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user = get_current_user()
            
            if user is None:
                raise Unauthorized('Authentication required')
            
            # Check if user has required roles
            if roles and user.role not in roles:
                raise Forbidden('Insufficient permissions')
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def has_permission(user: User, resource: str, action: str) -> bool:
    """Check if a user has permission to perform an action on a resource.
    
    Args:
        user: The user to check permissions for.
        resource: The resource being accessed.
        action: The action being performed.
        
    Returns:
        bool: True if the user has permission, False otherwise.
    """
    # Admin users have all permissions
    if user.role == UserRole.ADMIN:
        return True
    
    # Define role-based access control (RBAC) rules
    permissions = {
        UserRole.ADMIN: {
            '*': ['*']  # Can do anything
        },
        UserRole.TEACHER: {
            'concept': ['create', 'read', 'update'],
            'problem': ['create', 'read', 'update'],
            'user': ['read'],
            'learning_path': ['create', 'read', 'update']
        },
        UserRole.LEARNER: {
            'concept': ['read'],
            'problem': ['read', 'submit'],
            'user': ['read_self'],
            'learning_path': ['read_self']
        }
    }
    
    # Get permissions for the user's role
    role_permissions = permissions.get(user.role, {})
    
    # Check if the user has the required permission
    resource_permissions = role_permissions.get(resource, [])
    
    # Check for wildcard permissions
    if '*' in role_permissions and ('*' in role_permissions['*'] or action in role_permissions['*']):
        return True
    
    return action in resource_permissions


def permission_required(resource: str, action: str):
    """Decorator to require specific permissions for a route.
    
    Args:
        resource: The resource being accessed.
        action: The action being performed.
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        @auth_required()
        def decorated_function(*args, **kwargs):
            user = get_current_user()
            
            if not has_permission(user, resource, action):
                raise Forbidden('Insufficient permissions')
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator
