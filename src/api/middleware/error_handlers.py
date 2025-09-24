

from http import HTTPStatus
from typing import Dict, Any, Optional
import logging

from flask import jsonify, request
from werkzeug.exceptions import HTTPException


class APIError(Exception):
    """Base exception for API errors."""
    
    def __init__(
        self,
        message: str,
        status_code: int = HTTPStatus.INTERNAL_SERVER_ERROR,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code or f"HTTP_{status_code}"
        self.details = details or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the error to a dictionary for JSON response."""
        return {
            'error': {
                'code': self.error_code,
                'message': self.message,
                'details': self.details
            }
        }


class ValidationError(APIError):
    """Raised when input validation fails."""
    
    def __init__(
        self,
        message: str = "Invalid input",
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        super().__init__(
            message=message,
            status_code=HTTPStatus.BAD_REQUEST,
            error_code="VALIDATION_ERROR",
            details=details or {}
        )


class AuthenticationError(APIError):
    """Raised when authentication fails."""
    
    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(
            message=message,
            status_code=HTTPStatus.UNAUTHORIZED,
            error_code="AUTHENTICATION_ERROR"
        )


class AuthorizationError(APIError):
    """Raised when a user is not authorized to access a resource."""
    
    def __init__(self, message: str = "Not authorized") -> None:
        super().__init__(
            message=message,
            status_code=HTTPStatus.FORBIDDEN,
            error_code="AUTHORIZATION_ERROR"
        )


class ResourceNotFoundError(APIError):
    """Raised when a requested resource is not found."""
    
    def __init__(self, resource: str, id: str) -> None:
        super().__init__(
            message=f"{resource} with ID {id} not found",
            status_code=HTTPStatus.NOT_FOUND,
            error_code="RESOURCE_NOT_FOUND"
        )


def register_error_handlers(app) -> None:
    """Register error handlers for the Flask application."""
    
    @app.errorhandler(APIError)
    def handle_api_error(error: APIError):
        """Handle API errors."""
        response = jsonify(error.to_dict())
        response.status_code = error.status_code
        return response
    
    @app.errorhandler(404)
    def handle_not_found(error):
        """Handle 404 errors."""
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': 'The requested URL was not found on the server.',
                'path': request.path
            }
        }), HTTPStatus.NOT_FOUND
    
    @app.errorhandler(405)
    def handle_method_not_allowed(error):
        """Handle 405 errors."""
        return jsonify({
            'error': {
                'code': 'METHOD_NOT_ALLOWED',
                'message': 'The method is not allowed for the requested URL.',
                'method': request.method,
                'path': request.path
            }
        }), HTTPStatus.METHOD_NOT_ALLOWED
    
    @app.errorhandler(500)
    def handle_internal_error(error):
        """Handle 500 errors."""
        # Log the error
        app.logger.error(f"Internal Server Error: {error}", exc_info=True)
        
        return jsonify({
            'error': {
                'code': 'INTERNAL_SERVER_ERROR',
                'message': 'An internal server error occurred.',
                'request_id': request.environ.get('REQUEST_ID', 'unknown')
            }
        }), HTTPStatus.INTERNAL_SERVER_ERROR
    
    @app.errorhandler(Exception)
    def handle_generic_exception(error):
        """Handle all other exceptions."""
        # Log the error
        app.logger.error(f"Unhandled exception: {error}", exc_info=True)
        
        if isinstance(error, HTTPException):
            return error
        
        return jsonify({
            'error': {
                'code': 'INTERNAL_SERVER_ERROR',
                'message': 'An unexpected error occurred.',
                'request_id': request.environ.get('REQUEST_ID', 'unknown')
            }
        }), HTTPStatus.INTERNAL_SERVER_ERROR
