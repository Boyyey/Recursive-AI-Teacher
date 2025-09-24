"""Recursive AI Teacher - An intelligent, self-improving teaching system.

This package provides the core functionality for the Recursive AI Teacher, including
knowledge representation, learning algorithms, and user management.
"""

__version__ = '0.1.0'

# Import core components
from .core.config import Config
from .core.models import (
    Concept, Problem, KnowledgeGraph, User, UserProgress, LearningPreference,
    LearningSession, LearningPath, AITeacher, TeachingStrategy, DifficultyLevel,
    LearningStyle, ConceptType
)

__all__ = [
    'Config',
    'Concept', 'Problem', 'KnowledgeGraph', 'User', 'UserProgress', 'LearningPreference',
    'LearningSession', 'LearningPath', 'AITeacher', 'TeachingStrategy', 'DifficultyLevel',
    'LearningStyle', 'ConceptType'
]
