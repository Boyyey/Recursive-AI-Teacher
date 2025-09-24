
from flask import Blueprint, request, jsonify, g
from http import HTTPStatus
from typing import Dict, List, Optional, Any
import uuid

from ....core.models.knowledge import (
    Concept, Problem, KnowledgeGraph, ConceptType, DifficultyLevel
)
from ....core.models.user import UserRole
from ..middleware.auth import auth_required, permission_required
from ..middleware.error_handlers import (
    APIError, ValidationError, ResourceNotFoundError
)

# Create blueprint
knowledge_bp = Blueprint('knowledge', __name__)

# In-memory storage (in a real app, this would be a database)
knowledge_graph = KnowledgeGraph()

# Helper functions
def get_concept_or_404(concept_id: str) -> Concept:
    """Get a concept by ID or raise 404 if not found."""
    concept = knowledge_graph.get_concept(concept_id)
    if not concept:
        raise ResourceNotFoundError("Concept", concept_id)
    return concept

def get_problem_or_404(problem_id: str) -> Problem:
    """Get a problem by ID or raise 404 if not found."""
    problem = knowledge_graph.problems.get(problem_id)
    if not problem:
        raise ResourceNotFoundError("Problem", problem_id)
    return problem

# Concept routes
@knowledge_bp.route('/concepts', methods=['GET'])
@auth_required()
def list_concepts():
    """List all concepts in the knowledge graph."""
    return jsonify({
        'concepts': [
            concept.to_dict() 
            for concept in knowledge_graph.concepts.values()
        ]
    }), HTTPStatus.OK

@knowledge_bp.route('/concepts', methods=['POST'])
@permission_required('concept', 'create')
def create_concept():
    """Create a new concept."""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['name', 'description', 'concept_type']
    for field in required_fields:
        if field not in data:
            raise ValidationError(f"Missing required field: {field}")
    
    # Create new concept
    concept = Concept(
        name=data['name'],
        description=data['description'],
        concept_type=ConceptType(data['concept_type']),
        difficulty=DifficultyLevel(data.get('difficulty', DifficultyLevel.BEGINNER.value)),
        prerequisites=data.get('prerequisites', []),
        related_concepts=data.get('related_concepts', {}),
        tags=data.get('tags', []),
        examples=data.get('examples', []),
        metadata=data.get('metadata', {})
    )
    
    # Add to knowledge graph
    knowledge_graph.add_concept(concept)
    
    return jsonify({
        'message': 'Concept created successfully',
        'concept': concept.to_dict()
    }), HTTPStatus.CREATED

@knowledge_bp.route('/concepts/<concept_id>', methods=['GET'])
@auth_required()
def get_concept(concept_id: str):
    """Get a concept by ID."""
    concept = get_concept_or_404(concept_id)
    return jsonify(concept.to_dict()), HTTPStatus.OK

@knowledge_bp.route('/concepts/<concept_id>', methods=['PUT'])
@permission_required('concept', 'update')
def update_concept(concept_id: str):
    """Update a concept."""
    concept = get_concept_or_404(concept_id)
    data = request.get_json()
    
    # Update fields
    for field in ['name', 'description', 'concept_type', 'difficulty', 
                 'prerequisites', 'related_concepts', 'tags', 'examples', 'metadata']:
        if field in data:
            setattr(concept, field, data[field])
    
    return jsonify({
        'message': 'Concept updated successfully',
        'concept': concept.to_dict()
    }), HTTPStatus.OK

@knowledge_bp.route('/concepts/<concept_id>', methods=['DELETE'])
@permission_required('concept', 'delete')
def delete_concept(concept_id: str):
    """Delete a concept."""
    concept = get_concept_or_404(concept_id)
    
    # In a real app, you would check for dependencies before deleting
    # and handle cascading deletes if needed
    
    # Remove from knowledge graph
    del knowledge_graph.concepts[concept_id]
    
    return '', HTTPStatus.NO_CONTENT

# Problem routes
@knowledge_bp.route('/problems', methods=['GET'])
@auth_required()
def list_problems():
    """List all problems in the knowledge graph."""
    return jsonify({
        'problems': [
            problem.to_dict() 
            for problem in knowledge_graph.problems.values()
        ]
    }), HTTPStatus.OK

@knowledge_bp.route('/problems', methods=['POST'])
@permission_required('problem', 'create')
def create_problem():
    """Create a new problem."""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['concept_id', 'question', 'solution', 'difficulty']
    for field in required_fields:
        if field not in data:
            raise ValidationError(f"Missing required field: {field}")
    
    # Check if concept exists
    if data['concept_id'] not in knowledge_graph.concepts:
        raise ValidationError(f"Concept {data['concept_id']} does not exist")
    
    # Create new problem
    problem = Problem(
        concept_id=data['concept_id'],
        question=data['question'],
        solution=data['solution'],
        difficulty=DifficultyLevel(data['difficulty']),
        hints=data.get('hints', []),
        explanation=data.get('explanation', ''),
        metadata=data.get('metadata', {})
    )
    
    # Add to knowledge graph
    knowledge_graph.add_problem(problem)
    
    return jsonify({
        'message': 'Problem created successfully',
        'problem': problem.to_dict()
    }), HTTPStatus.CREATED

@knowledge_bp.route('/problems/<problem_id>', methods=['GET'])
@auth_required()
def get_problem(problem_id: str):
    """Get a problem by ID."""
    problem = get_problem_or_404(problem_id)
    return jsonify(problem.to_dict()), HTTPStatus.OK

@knowledge_bp.route('/problems/<problem_id>', methods=['PUT'])
@permission_required('problem', 'update')
def update_problem(problem_id: str):
    """Update a problem."""
    problem = get_problem_or_404(problem_id)
    data = request.get_json()
    
    # Update fields
    for field in ['concept_id', 'question', 'solution', 'difficulty', 
                 'hints', 'explanation', 'metadata']:
        if field in data:
            setattr(problem, field, data[field])
    
    return jsonify({
        'message': 'Problem updated successfully',
        'problem': problem.to_dict()
    }), HTTPStatus.OK

@knowledge_bp.route('/problems/<problem_id>', methods=['DELETE'])
@permission_required('problem', 'delete')
def delete_problem(problem_id: str):
    """Delete a problem."""
    problem = get_problem_or_404(problem_id)
    
    # Remove from knowledge graph
    del knowledge_graph.problems[problem_id]
    
    return '', HTTPStatus.NO_CONTENT

# Knowledge graph operations
@knowledge_bp.route('/graph', methods=['GET'])
@auth_required()
def get_knowledge_graph():
    """Get the complete knowledge graph."""
    return jsonify(knowledge_graph.to_dict()), HTTPStatus.OK

@knowledge_bp.route('/concepts/<concept_id>/problems', methods=['GET'])
@auth_required()
def get_concept_problems(concept_id: str):
    """Get all problems for a concept."""
    # Verify concept exists
    get_concept_or_404(concept_id)
    
    problems = knowledge_graph.get_problems_for_concept(concept_id)
    return jsonify({
        'problems': [problem.to_dict() for problem in problems]
    }), HTTPStatus.OK

@knowledge_bp.route('/concepts/<concept_id>/related', methods=['GET'])
@auth_required()
def get_related_concepts(concept_id: str):
    """Get concepts related to a given concept."""
    concept = get_concept_or_404(concept_id)
    
    related = []
    for related_id, relevance in concept.related_concepts.items():
        related_concept = knowledge_graph.get_concept(related_id)
        if related_concept:
            related.append({
                'concept': related_concept.to_dict(),
                'relevance': relevance
            })
    
    return jsonify({
        'related_concepts': related
    }), HTTPStatus.OK

# Search and exploration
@knowledge_bp.route('/search', methods=['GET'])
@auth_required()
def search():
    """Search for concepts and problems."""
    query = request.args.get('q', '').lower()
    if not query:
        return jsonify({
            'concepts': [],
            'problems': []
        }), HTTPStatus.OK
    
    # Simple search implementation
    matched_concepts = [
        concept.to_dict()
        for concept in knowledge_graph.concepts.values()
        if (query in concept.name.lower() or 
            query in concept.description.lower() or
            any(query in tag.lower() for tag in concept.tags))
    ]
    
    matched_problems = [
        problem.to_dict()
        for problem in knowledge_graph.problems.values()
        if (query in problem.question.lower() or 
            query in problem.solution.lower())
    ]
    
    return jsonify({
        'concepts': matched_concepts,
        'problems': matched_problems
    }), HTTPStatus.OK
