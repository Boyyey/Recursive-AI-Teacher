"""
SQLAlchemy models for knowledge representation.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Enum, JSON, ForeignKey, Table, Text
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.sql import func
import enum
import uuid

from ...core.database import Base

# Association table for many-to-many relationship between concepts
concept_relationships = Table(
    'concept_relationships',
    Base.metadata,
    Column('parent_id', String(36), ForeignKey('concepts.id', ondelete='CASCADE'), primary_key=True),
    Column('child_id', String(36), ForeignKey('concepts.id', ondelete='CASCADE'), primary_key=True),
    Column('relationship_type', String(50)),  # e.g., 'prerequisite', 'related', 'part_of'
    Column('weight', Float, default=1.0)  # Strength of the relationship
)

# Association table for concept tags
concept_tags = Table(
    'concept_tags',
    Base.metadata,
    Column('concept_id', String(36), ForeignKey('concepts.id', ondelete='CASCADE'), primary_key=True),
    Column('tag_id', String(36), ForeignKey('tags.id', ondelete='CASCADE'), primary_key=True)
)

class ConceptType(enum.Enum):
    """Types of concepts in the knowledge graph."""
    CONCEPT = "concept"
    TOPIC = "topic"
    SUBJECT = "subject"
    THEORY = "theory"
    PRINCIPLE = "principle"
    SKILL = "skill"
    METHOD = "method"
    TOOL = "tool"
    FRAMEWORK = "framework"
    ALGORITHM = "algorithm"
    DATA_STRUCTURE = "data_structure"
    DESIGN_PATTERN = "design_pattern"

class DifficultyLevel(enum.Enum):
    """Difficulty levels for concepts and problems."""
    BEGINNER = "beginner"
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    ADVANCED = "advanced"
    EXPERT = "expert"

class Tag(Base):
    """
    Tag model for categorizing concepts and problems.
    """
    __tablename__ = 'tags'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    color = Column(String(7), default='#808080')  # Hex color code
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    concepts = relationship('Concept', secondary=concept_tags, back_populates='tags')
    
    def __repr__(self):
        return f"<Tag {self.name}>"

class Concept(Base):
    """     
    Concept model representing a unit of knowledge.
    """
    __tablename__ = 'concepts'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=False)
    content = Column(Text, nullable=True)  # Detailed content in Markdown
    concept_type = Column(Enum(ConceptType), default=ConceptType.CONCEPT)
    difficulty = Column(Enum(DifficultyLevel), default=DifficultyLevel.BEGINNER)
    
    # Metadata
    metadata_ = Column('metadata', JSON, default=dict)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    tags = relationship('Tag', secondary=concept_tags, back_populates='concepts')
    related_concepts = relationship(
        'Concept',
        secondary=concept_relationships,
        primaryjoin=id==concept_relationships.c.parent_id,
        secondaryjoin=id==concept_relationships.c.child_id,
        backref='parent_concepts'
    )
    problems = relationship('Problem', back_populates='concept')
    examples = relationship('Example', back_populates='concept')
    
    def __repr__(self):
        return f"<Concept {self.name} ({self.concept_type.value})>"
    
    @property
    def prerequisites(self):
        """Get prerequisite concepts."""
        return [rel.child for rel in self.parent_relationships if rel.relationship_type == 'prerequisite']
    
    @property
    def related(self):
        """Get related concepts."""
        return [rel.child for rel in self.parent_relationships if rel.relationship_type == 'related']

class Problem(Base):
    """
    Problem model representing exercises or questions for learning concepts.
    """
    __tablename__ = 'problems'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    concept_id = Column(String(36), ForeignKey('concepts.id', ondelete='CASCADE'), nullable=False, index=True)
    
    # Problem details
    question = Column(Text, nullable=False)
    solution = Column(Text, nullable=False)
    difficulty = Column(Enum(DifficultyLevel), default=DifficultyLevel.MEDIUM)
    explanation = Column(Text, nullable=True)
    
    # Hints and feedback
    hints = Column(JSON, default=list)  # List of hints in increasing order of helpfulness
    feedback = Column(JSON, default=dict)  # Feedback for different types of answers
    
    # Metadata
    metadata_ = Column('metadata', JSON, default=dict)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    concept = relationship('Concept', back_populates='problems')
    attempts = relationship('ProblemAttempt', back_populates='problem')
    
    def __repr__(self):
        return f"<Problem for Concept {self.concept_id}>"

class Example(Base):
    """
    Example model for demonstrating concepts.
    """
    __tablename__ = 'examples'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    concept_id = Column(String(36), ForeignKey('concepts.id', ondelete='CASCADE'), nullable=False, index=True)
    
    # Example details
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    content = Column(Text, nullable=False)  # Content in Markdown
    code = Column(Text, nullable=True)  # Optional code example
    
    # Metadata
    language = Column(String(50), nullable=True)  # For code examples
    source = Column(String(255), nullable=True)  # Source of the example
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    concept = relationship('Concept', back_populates='examples')
    
    def __repr__(self):
        return f"<Example {self.title} for Concept {self.concept_id}>"
