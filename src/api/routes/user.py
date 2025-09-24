"""
User management routes for the API.

This module handles user profiles, preferences, and progress tracking.
"""

from flask import Blueprint, request, jsonify, g
from http import HTTPStatus
from typing import Dict, List, Optional, Any

from ....core.models.user import User, UserRole, UserProgress, LearningPreference
from ..middleware.auth import auth_required, permission_required
from ..middleware.error_handlers import (
    APIError, ValidationError, ResourceNotFoundError
)

# Create blueprint
user_bp = Blueprint('user', __name__)

# In-memory user storage (in a real app, this would be a database)
users_db: Dict[str, Dict[str, Any]] = {}

# Helper functions
def get_user_or_404(user_id: str) -> User:
    """Get a user by ID or raise 404 if not found."""
    user_data = users_db.get(user_id)
    if not user_data:
        raise ResourceNotFoundError("User", user_id)
    return user_data['user']

# User profile routes
@user_bp.route('/profile', methods=['GET'])
@auth_required()
def get_user_profile():
    """Get the current user's profile."""
    user = g.current_user
    return jsonify({
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'role': user.role.value,
        'is_active': user.is_active,
        'created_at': user.created_at.isoformat(),
        'last_login': user.last_login.isoformat() if user.last_login else None,
        'preferences': user.preferences.to_dict() if hasattr(user, 'preferences') else {}
    }), HTTPStatus.OK

@user_bp.route('/profile', methods=['PUT'])
@auth_required()
def update_user_profile():
    """Update the current user's profile."""
    user = g.current_user
    data = request.get_json()
    
    # Update allowed fields
    allowed_fields = ['username', 'email']
    for field in allowed_fields:
        if field in data:
            setattr(user, field, data[field])
    
    # Update password if provided
    if 'password' in data:
        # In a real app, you would hash the password before storing it
        users_db[user.id]['password'] = data['password']
    
    return jsonify({
        'message': 'Profile updated successfully',
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role.value
        }
    }), HTTPStatus.OK

# User preferences routes
@user_bp.route('/preferences', methods=['GET'])
@auth_required()
def get_user_preferences():
    """Get the current user's preferences."""
    user = g.current_user
    return jsonify({
        'preferences': user.preferences.to_dict()
    }), HTTPStatus.OK

@user_bp.route('/preferences', methods=['PUT'])
@auth_required()
def update_user_preferences():
    """Update the current user's preferences."""
    user = g.current_user
    data = request.get_json()
    
    if not data:
        raise ValidationError("No preferences provided")
    
    # Update preferences
    user.update_preferences(data)
    
    return jsonify({
        'message': 'Preferences updated successfully',
        'preferences': user.preferences.to_dict()
    }), HTTPStatus.OK

# User progress routes
@user_bp.route('/progress', methods=['GET'])
@auth_required()
def get_user_progress():
    """Get the current user's learning progress."""
    progress = g.current_user.progress
    return jsonify({
        'user_id': g.current_user.id,
        'completed_concepts': list(progress.completed_concepts),
        'in_progress': progress.in_progress,
        'completed_problems': list(progress.completed_problems),
        'attempted_problems': {
            pid: attempts 
            for pid, attempts in progress.attempted_problems.items()
        },
        'streak_days': progress.streak_days,
        'total_learning_time': progress.total_learning_time,
        'achievements': progress.achievements,
        'last_activity': progress.last_activity.isoformat() if progress.last_activity else None
    }), HTTPStatus.OK

# Admin routes
@user_bp.route('/users', methods=['GET'])
@permission_required('user', 'read')
def list_users():
    """List all users (admin only)."""
    # In a real app, you would paginate this
    users = [
        {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role.value,
            'is_active': user.is_active,
            'created_at': user.created_at.isoformat(),
            'last_login': user.last_login.isoformat() if user.last_login else None
        }
        for user_data in users_db.values()
        for user in [user_data['user']]
    ]
    
    return jsonify({
        'users': users
    }), HTTPStatus.OK

@user_bp.route('/users/<user_id>', methods=['GET'])
@permission_required('user', 'read')
def get_user(user_id: str):
    """Get a user's profile (admin only)."""
    user = get_user_or_404(user_id)
    
    return jsonify({
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'role': user.role.value,
        'is_active': user.is_active,
        'created_at': user.created_at.isoformat(),
        'last_login': user.last_login.isoformat() if user.last_login else None,
        'preferences': user.preferences.to_dict() if hasattr(user, 'preferences') else {}
    }), HTTPStatus.OK

@user_bp.route('/users/<user_id>/role', methods=['PUT'])
@permission_required('user', 'update')
def update_user_role(user_id: str):
    """Update a user's role (admin only)."""
    user = get_user_or_404(user_id)
    data = request.get_json()
    
    if not data or 'role' not in data:
        raise ValidationError("Missing required field: role")
    
    try:
        new_role = UserRole(data['role'])
    except ValueError:
        raise ValidationError(f"Invalid role: {data['role']}")
    
    # Prevent users from demoting themselves from admin
    if (user.id == g.current_user.id and 
        user.role == UserRole.ADMIN and 
        new_role != UserRole.ADMIN):
        raise APIError("Cannot remove your own admin role", 
                      status_code=HTTPStatus.FORBIDDEN)
    
    user.role = new_role
    
    return jsonify({
        'message': f'User role updated to {new_role.value}',
        'user': {
            'id': user.id,
            'username': user.username,
            'role': user.role.value
        }
    }), HTTPStatus.OK

@user_bp.route('/users/<user_id>/status', methods=['PUT'])
@permission_required('user', 'update')
def update_user_status(user_id: str):
    """Update a user's active status (admin only)."""
    user = get_user_or_404(user_id)
    data = request.get_json()
    
    if not data or 'is_active' not in data:
        raise ValidationError("Missing required field: is_active")
    
    # Prevent users from deactivating themselves
    if user.id == g.current_user.id and not data['is_active']:
        raise APIError("Cannot deactivate your own account", 
                      status_code=HTTPStatus.FORBIDDEN)
    
    user.is_active = bool(data['is_active'])
    
    return jsonify({
        'message': f'User account {"activated" if user.is_active else "deactivated"}',
        'user': {
            'id': user.id,
            'username': user.username,
            'is_active': user.is_active
        }
    }), HTTPStatus.OK