"""
Data models for the Recursive AI Teacher.

This module contains all the data models used throughout the application,
including knowledge representation, user management, and learning tracking.
"""

# Import base model and enums
from .base import BaseModel
from .knowledge_model import Concept, Problem, ConceptType, DifficultyLevel, Tag, Example
from .user_model import User, UserPreference, UserProgress, Role
from .learning_session_model import (
    LearningSession, LearningSessionStatus, 
    Interaction, InteractionType,
    LearningPath,
    AITeacherModel, AITeacherInteraction,
    KnowledgeGap
)

# Re-export all models
__all__ = [
    # Base
    'BaseModel',
    
    # Knowledge models
    'Concept', 'Problem', 'ConceptType', 'DifficultyLevel', 'Tag', 'Example',
    
    # User models
    'User', 'UserPreference', 'UserProgress', 'Role',
    
    # Learning session models
    'LearningSession', 'LearningSessionStatus',
    'Interaction', 'InteractionType',
    'LearningPath',
    'AITeacherModel', 'AITeacherInteraction',
    'KnowledgeGap'
]

# Create a mapping of model names to model classes for dynamic loading
MODEL_CLASSES = {cls.__name__: cls for cls in [
    # Knowledge models
    Concept, Problem, Tag, Example,
    
    # User models
    User, UserPreference, UserProgress, Role,
    
    # Learning session models
    LearningSession, Interaction, LearningPath, AITeacherInteraction, KnowledgeGap
]}

def get_model_class(model_name: str):
    """Get a model class by its name."""
    return MODEL_CLASSES.get(model_name)
