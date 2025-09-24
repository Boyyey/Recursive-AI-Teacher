

from flask import Blueprint, request, jsonify, current_app
from http import HTTPStatus
from datetime import datetime, timedelta

from ....core.models.user import User, UserRole, UserProgress, LearningPreference
from ....core.config import Config
from ..middleware.auth import generate_jwt_token
from ..middleware.error_handlers import (
    APIError, ValidationError, AuthenticationError, AuthorizationError
)

# Create blueprint
auth_bp = Blueprint('auth', __name__)

# Mock user database (in a real app, this would be a database)
users_db = {}


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user."""
    data = request.get_json()
    
    # Validate input
    required_fields = ['username', 'email', 'password']
    for field in required_fields:
        if not data.get(field):
            raise ValidationError(f"Missing required field: {field}")
    
    # Check if user already exists
    if any(u.email == data['email'] for u in users_db.values()):
        raise ValidationError("Email already registered")
    
    if any(u.username == data['username'] for u in users_db.values()):
        raise ValidationError("Username already taken")
    
    # Create new user
    user_id = str(len(users_db) + 1)
    user = User(
        id=user_id,
        username=data['username'],
        email=data['email'],
        role=UserRole.LEARNER,  # Default role
        preferences=LearningPreference()
    )
    
    # In a real app, you would hash the password before storing it
    users_db[user_id] = {
        'user': user,
        'password': data['password']  # This should be hashed in production
    }
    
    # Generate JWT token
    token = generate_jwt_token(
        user_id=user_id,
        roles=[user.role.value],
        expires_in=Config.JWT_EXPIRATION_SECONDS
    )
    
    return jsonify({
        'message': 'User registered successfully',
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role.value
        },
        'token': token
    }), HTTPStatus.CREATED


@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate a user and return a JWT token."""
    data = request.get_json()
    
    # Validate input
    if not data.get('email') or not data.get('password'):
        raise ValidationError("Email and password are required")
    
    # Find user by email
    user_data = next(
        (u for u in users_db.values() 
         if u['user'].email == data['email'] and u['password'] == data['password']), 
        None
    )
    
    if not user_data:
        raise AuthenticationError("Invalid email or password")
    
    user = user_data['user']
    
    # Generate JWT token
    token = generate_jwt_token(
        user_id=user.id,
        roles=[user.role.value],
        expires_in=Config.JWT_EXPIRATION_SECONDS
    )
    
    return jsonify({
        'message': 'Login successful',
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role.value
        },
        'token': token,
        'expires_in': Config.JWT_EXPIRATION_SECONDS
    }), HTTPStatus.OK


@auth_bp.route('/refresh', methods=['POST'])
def refresh_token():
    """Refresh an expired JWT token."""
    # In a real app, you would validate the refresh token
    # For now, we'll just return a new token with the same user ID
    
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        raise AuthenticationError("Invalid or missing token")
    
    old_token = auth_header.split(' ')[1]
    
    try:
        # In a real app, you would validate the refresh token here
        # For now, we'll just extract the user ID from the old token
        from ..middleware.auth import decode_jwt_token
        payload = decode_jwt_token(old_token)
        user_id = payload['sub']
        roles = payload.get('roles', [UserRole.LEARNER.value])
        
        # Generate new token
        token = generate_jwt_token(
            user_id=user_id,
            roles=roles,
            expires_in=Config.JWT_EXPIRATION_SECONDS
        )
        
        return jsonify({
            'token': token,
            'expires_in': Config.JWT_EXPIRATION_SECONDS
        }), HTTPStatus.OK
        
    except Exception as e:
        raise AuthenticationError(f"Invalid token: {str(e)}")


@auth_bp.route('/me', methods=['GET'])
@auth_required()
def get_current_user():
    """Get the current authenticated user's profile."""
    from flask import g
    
    user = g.current_user
    return jsonify({
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'role': user.role.value,
        'preferences': user.preferences.to_dict() if hasattr(user, 'preferences') else {}
    }), HTTPStatus.OK


@auth_bp.route('/preferences', methods=['GET', 'PUT'])
@auth_required()
def manage_preferences():
    """Get or update the current user's preferences."""
    from flask import g
    
    user = g.current_user
    
    if request.method == 'GET':
        return jsonify({
            'preferences': user.preferences.to_dict()
        }), HTTPStatus.OK
    
    # Update preferences
    data = request.get_json()
    
    if not data:
        raise ValidationError("No preferences provided")
    
    # In a real app, you would validate the input data
    for key, value in data.items():
        if hasattr(user.preferences, key):
            setattr(user.preferences, key, value)
    
    return jsonify({
        'message': 'Preferences updated successfully',
        'preferences': user.preferences.to_dict()
    }), HTTPStatus.OK
