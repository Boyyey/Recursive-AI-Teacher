

from flask import Blueprint, request, jsonify, g
from http import HTTPStatus
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

from ....core.models.knowledge import (
    Concept, Problem, KnowledgeGraph, DifficultyLevel
)
from ....core.models.learning import (
    LearningSession, LearningPath, AITeacher, LearningSessionState
)
from ....core.models.user import UserRole
from ..middleware.auth import auth_required, permission_required
from ..middleware.error_handlers import (
    APIError, ValidationError, ResourceNotFoundError
)

# Create blueprint
learning_bp = Blueprint('learning', __name__)

# In-memory storage (in a real app, this would be a database)
learning_sessions: Dict[str, LearningSession] = {}

# Helper functions
def get_learning_session(session_id: str) -> LearningSession:
    """Get a learning session by ID or raise 404 if not found."""
    session = learning_sessions.get(session_id)
    if not session:
        raise ResourceNotFoundError("Learning session", session_id)
    return session

def get_user_sessions(user_id: str) -> List[Dict[str, Any]]:
    """Get all learning sessions for a user."""
    return [
        session.to_dict()
        for session in learning_sessions.values()
        if session.user_id == user_id
    ]

# Learning session routes
@learning_bp.route('/sessions', methods=['GET'])
@auth_required()
def list_learning_sessions():
    """List all learning sessions for the current user."""
    user_sessions = get_user_sessions(g.current_user.id)
    return jsonify({
        'sessions': user_sessions
    }), HTTPStatus.OK

@learning_bp.route('/sessions', methods=['POST'])
@auth_required()
def create_learning_session():
    """Create a new learning session."""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['concept_id']
    for field in required_fields:
        if not data.get(field):
            raise ValidationError(f"Missing required field: {field}")
    
    # In a real app, you would get the knowledge graph from a database
    knowledge_graph = KnowledgeGraph()  # This would be populated from storage
    
    # Create AI teacher for this session
    teacher = AITeacher(
        knowledge_graph=knowledge_graph,
        user=g.current_user
    )
    
    # Start a new learning session
    session = teacher.start_teaching_session(concept_id=data['concept_id'])
    learning_sessions[session.id] = session
    
    return jsonify({
        'message': 'Learning session created successfully',
        'session': session.to_dict()
    }), HTTPStatus.CREATED

@learning_bp.route('/sessions/<session_id>', methods=['GET'])
@auth_required()
def get_learning_session_route(session_id: str):
    """Get a learning session by ID."""
    session = get_learning_session(session_id)
    
    # Verify the session belongs to the current user
    if session.user_id != g.current_user.id and g.current_user.role != UserRole.ADMIN:
        raise APIError("Not authorized to access this session", status_code=HTTPStatus.FORBIDDEN)
    
    return jsonify(session.to_dict()), HTTPStatus.OK

@learning_bp.route('/sessions/<session_id>/complete', methods=['POST'])
@auth_required()
def complete_learning_session(session_id: str):
    """Mark a learning session as completed."""
    session = get_learning_session(session_id)
    
    # Verify the session belongs to the current user
    if session.user_id != g.current_user.id and g.current_user.role != UserRole.ADMIN:
        raise APIError("Not authorized to modify this session", status_code=HTTPStatus.FORBIDDEN)
    
    session.complete()
    
    # In a real app, you would update the user's progress here
    
    return jsonify({
        'message': 'Learning session completed',
        'session': session.to_dict()
    }), HTTPStatus.OK

@learning_bp.route('/sessions/<session_id>/abandon', methods=['POST'])
@auth_required()
def abandon_learning_session(session_id: str):
    """Abandon a learning session."""
    session = get_learning_session(session_id)
    
    # Verify the session belongs to the current user
    if session.user_id != g.current_user.id and g.current_user.role != UserRole.ADMIN:
        raise APIError("Not authorized to modify this session", status_code=HTTPStatus.FORBIDDEN)
    
    session.abandon()
    
    return jsonify({
        'message': 'Learning session abandoned',
        'session': session.to_dict()
    }), HTTPStatus.OK

# Problem solving routes
@learning_bp.route('/sessions/<session_id>/problem', methods=['GET'])
@auth_required()
def get_next_problem(session_id: str):
    """Get the next problem for a learning session."""
    session = get_learning_session(session_id)
    
    # Verify the session belongs to the current user
    if session.user_id != g.current_user.id and g.current_user.role != UserRole.ADMIN:
        raise APIError("Not authorized to access this session", status_code=HTTPStatus.FORBIDDEN)
    
    # In a real app, you would get the knowledge graph from a database
    knowledge_graph = KnowledgeGraph()  # This would be populated from storage
    
    # Create AI teacher for this session
    teacher = AITeacher(
        knowledge_graph=knowledge_graph,
        user=g.current_user,
        learning_session=session
    )
    
    # Generate a problem for the current concept
    problem = teacher.generate_problem(
        concept_id=session.concept_id,
        difficulty=teacher._determine_appropriate_difficulty()
    )
    
    # Add problem to knowledge graph (in a real app, it would already be there)
    knowledge_graph.add_problem(problem)
    
    return jsonify({
        'problem': problem.to_dict(),
        'session_id': session_id
    }), HTTPStatus.OK

@learning_bp.route('/sessions/<session_id>/solve', methods=['POST'])
@auth_required()
def submit_solution(session_id: str):
    """Submit a solution to a problem."""
    session = get_learning_session(session_id)
    
    # Verify the session belongs to the current user
    if session.user_id != g.current_user.id and g.current_user.role != UserRole.ADMIN:
        raise APIError("Not authorized to access this session", status_code=HTTPStatus.FORBIDDEN)
    
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['problem_id', 'solution']
    for field in required_fields:
        if not data.get(field):
            raise ValidationError(f"Missing required field: {field}")
    
    # In a real app, you would get the knowledge graph from a database
    knowledge_graph = KnowledgeGraph()  # This would be populated from storage
    
    # Create AI teacher for this session
    teacher = AITeacher(
        knowledge_graph=knowledge_graph,
        user=g.current_user,
        learning_session=session
    )
    
    # Evaluate the solution
    evaluation = teacher.evaluate_response(
        problem_id=data['problem_id'],
        user_response=data['solution'],
        concept_id=session.concept_id
    )
    
    # Update session with the attempt
    session.add_activity_result(
        activity_id=data['problem_id'],
        is_correct=evaluation['is_correct'],
        confidence=evaluation['confidence'],
        hints_used=data.get('hints_used', 0)
    )
    
    # In a real app, you would update the user's progress here
    
    return jsonify({
        'evaluation': evaluation,
        'session': session.to_dict()
    }), HTTPStatus.OK

# Learning path routes
@learning_bp.route('/paths', methods=['POST'])
@auth_required()
def create_learning_path():
    """Create a personalized learning path."""
    data = request.get_json()
    
    # Validate required fields
    if not data.get('target_concept_id'):
        raise ValidationError("Missing required field: target_concept_id")
    
    # In a real app, you would get the knowledge graph from a database
    knowledge_graph = KnowledgeGraph()  # This would be populated from storage
    
    # Create learning path
    learning_path = LearningPath(
        user_id=g.current_user.id,
        knowledge_graph=knowledge_graph,
        user_progress=g.current_user.progress,
        preferences=g.current_user.preferences
    )
    
    # Generate the path
    learning_path.generate_path(target_concept_id=data['target_concept_id'])
    
    return jsonify({
        'learning_path': {
            'target_concept_id': data['target_concept_id'],
            'path': learning_path.path,
            'progress': learning_path.get_progress(),
            'total_steps': len(learning_path.path)
        }
    }), HTTPStatus.CREATED

@learning_bp.route('/paths/next', methods=['GET'])
@auth_required()
def get_next_concept():
    """Get the next concept to learn in the current learning path."""
    # In a real app, you would get the learning path from a database
    # For now, we'll create a new one each time
    
    target_concept_id = request.args.get('target_concept_id')
    
    # In a real app, you would get the knowledge graph from a database
    knowledge_graph = KnowledgeGraph()  # This would be populated from storage
    
    # Create learning path
    learning_path = LearningPath(
        user_id=g.current_user.id,
        knowledge_graph=knowledge_graph,
        user_progress=g.current_user.progress,
        preferences=g.current_user.preferences
    )
    
    # Generate or continue the path
    learning_path.generate_path(target_concept_id=target_concept_id)
    
    # Get the next concept
    next_concept_info = learning_path.get_next_concept()
    if not next_concept_info:
        return jsonify({
            'message': 'No more concepts to learn',
            'is_complete': True
        }), HTTPStatus.OK
    
    next_concept, progress = next_concept_info
    
    # Move to the next concept for the next request
    learning_path.move_to_next_concept()
    
    return jsonify({
        'concept': next_concept.to_dict(),
        'progress': progress,
        'is_complete': False
    }), HTTPStatus.OK

# Progress tracking
@learning_bp.route('/progress', methods=['GET'])
@auth_required()
def get_learning_progress():
    """Get the current user's learning progress."""
    # In a real app, you would get this from a database
    return jsonify({
        'user_id': g.current_user.id,
        'completed_concepts': list(g.current_user.progress.completed_concepts),
        'in_progress': g.current_user.progress.in_progress,
        'completed_problems': list(g.current_user.progress.completed_problems),
        'streak_days': g.current_user.progress.streak_days,
        'total_learning_time': g.current_user.progress.total_learning_time,
        'achievements': g.current_user.progress.achievements
    }), HTTPStatus.OK

@learning_bp.route('/progress/<concept_id>', methods=['GET'])
@auth_required()
def get_concept_progress(concept_id: str):
    """Get the user's progress for a specific concept."""
    progress = g.current_user.progress.in_progress.get(concept_id, 0.0)
    is_completed = concept_id in g.current_user.progress.completed_concepts
    
    # Get related problems
    knowledge_graph = KnowledgeGraph()  # This would be populated from storage
    problems = knowledge_graph.get_problems_for_concept(concept_id)
    
    # Calculate problem stats
    problem_stats = []
    for problem in problems:
        attempts = g.current_user.progress.attempted_problems.get(problem.id, [])
        problem_stats.append({
            'problem_id': problem.id,
            'attempts': len(attempts),
            'solved': any(attempts),
            'last_attempt': max(attempts) if attempts else None
        })
    
    return jsonify({
        'concept_id': concept_id,
        'progress': 1.0 if is_completed else progress,
        'is_completed': is_completed,
        'problems': problem_stats,
        'last_activity': g.current_user.progress.last_activity.isoformat() 
                         if g.current_user.progress.last_activity else None
    }), HTTPStatus.OK
