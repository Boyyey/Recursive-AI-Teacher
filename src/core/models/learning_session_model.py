"""
SQLAlchemy models for learning sessions, paths, and AI teacher interactions.
"""
from datetime import datetime
from enum import Enum as PyEnum
from typing import List, Optional, Dict, Any
from uuid import uuid4, UUID

from sqlalchemy import (
    Column, String, Text, Float, Integer, Boolean, ForeignKey, 
    DateTime, Enum, JSON, Table, UniqueConstraint, CheckConstraint
)
from sqlalchemy.orm import relationship, validates
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB

from ..database import Base

# Association table for many-to-many relationship between LearningPath and Concept
path_concept_association = Table(
    'path_concept_association',
    Base.metadata,
    Column('learning_path_id', PG_UUID(as_uuid=True), ForeignKey('learning_paths.id')),
    Column('concept_id', PG_UUID(as_uuid=True), ForeignKey('concepts.id'))
)

# Association table for many-to-many relationship between LearningPath and Problem
path_problem_association = Table(
    'path_problem_association',
    Base.metadata,
    Column('learning_path_id', PG_UUID(as_uuid=True), ForeignKey('learning_paths.id')),
    Column('problem_id', PG_UUID(as_uuid=True), ForeignKey('problems.id'))
)

class LearningSessionStatus(str, PyEnum):
    """Status of a learning session."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    PAUSED = "paused"
    COMPLETED = "completed"
    ABANDONED = "abandoned"

class LearningSession(Base):
    """Model representing a learning session for a user."""
    __tablename__ = "learning_sessions"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey('users.id'), nullable=False, index=True)
    current_concept_id = Column(PG_UUID(as_uuid=True), ForeignKey('concepts.id'), nullable=True)
    current_problem_id = Column(PG_UUID(as_uuid=True), ForeignKey('problems.id'), nullable=True)
    
    status = Column(Enum(LearningSessionStatus), default=LearningSessionStatus.NOT_STARTED, nullable=False)
    start_time = Column(DateTime, default=datetime.utcnow, nullable=False)
    end_time = Column(DateTime, nullable=True)
    duration_seconds = Column(Integer, default=0)  # Total active learning time in seconds
    metadata_ = Column('metadata', JSONB, default=dict)  # For storing additional session data
    
    # Relationships
    user = relationship("User", back_populates="learning_sessions")
    current_concept = relationship("Concept", foreign_keys=[current_concept_id])
    current_problem = relationship("Problem", foreign_keys=[current_problem_id])
    interactions = relationship("Interaction", back_populates="session", cascade="all, delete-orphan")
    
    __table_args__ = (
        CheckConstraint(
            "status IN ('not_started', 'in_progress', 'paused', 'completed', 'abandoned')",
            name="valid_learning_session_status"
        ),
    )
    
    def __repr__(self):
        return f"<LearningSession(id={self.id}, user_id={self.user_id}, status={self.status})>"

class InteractionType(str, PyEnum):
    """Type of interaction between user and AI teacher."""
    CONCEPT_EXPLANATION = "concept_explanation"
    PROBLEM_SOLUTION = "problem_solution"
    HINT_REQUEST = "hint_request"
    SOLUTION_VERIFICATION = "solution_verification"
    FEEDBACK = "feedback"
    QUESTION = "question"

class Interaction(Base):
    """Model representing an interaction between user and AI teacher during a learning session."""
    __tablename__ = "interactions"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    session_id = Column(PG_UUID(as_uuid=True), ForeignKey('learning_sessions.id'), nullable=False, index=True)
    interaction_type = Column(Enum(InteractionType), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Content of the interaction
    user_input = Column(Text, nullable=True)
    ai_response = Column(Text, nullable=True)
    metadata_ = Column('metadata', JSONB, default=dict)  # For storing additional interaction data
    
    # Relationships
    session = relationship("LearningSession", back_populates="interactions")
    
    __table_args__ = (
        CheckConstraint(
            "interaction_type IN ('concept_explanation', 'problem_solution', 'hint_request', 'solution_verification', 'feedback', 'question')",
            name="valid_interaction_type"
        ),
    )
    
    def __repr__(self):
        return f"<Interaction(id={self.id}, type={self.interaction_type}, session_id={self.session_id})>"

class LearningPath(Base):
    """Model representing a personalized learning path for a user."""
    __tablename__ = "learning_paths"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey('users.id'), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    metadata_ = Column('metadata', JSONB, default=dict)  # For storing additional path data
    
    # Relationships
    user = relationship("User", back_populates="learning_paths")
    concepts = relationship("Concept", secondary=path_concept_association, back_populates="learning_paths")
    problems = relationship("Problem", secondary=path_problem_association, back_populates="learning_paths")
    
    def __repr__(self):
        return f"<LearningPath(id={self.id}, name='{self.name}', user_id={self.user_id})>"

class AITeacherModel(str, PyEnum):
    """AI model used by the AI teacher."""
    GPT_4 = "gpt-4"
    GPT_3_5_TURBO = "gpt-3.5-turbo"
    CLAUDE_3_OPUS = "claude-3-opus"
    CLAUDE_3_SONNET = "claude-3-sonnet"

class AITeacherInteraction(Base):
    """Model representing AI teacher's interactions and model usage."""
    __tablename__ = "ai_teacher_interactions"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    interaction_id = Column(PG_UUID(as_uuid=True), ForeignKey('interactions.id'), nullable=False, index=True)
    ai_model = Column(Enum(AITeacherModel), nullable=False)
    prompt_tokens = Column(Integer, nullable=False)
    completion_tokens = Column(Integer, nullable=False)
    total_tokens = Column(Integer, nullable=False)
    cost = Column(Float, nullable=False)  # Cost in USD
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    metadata_ = Column('metadata', JSONB, default=dict)  # For storing additional AI interaction data
    
    # Relationships
    interaction = relationship("Interaction", backref="ai_interaction")
    
    def __repr__(self):
        return f"<AITeacherInteraction(id={self.id}, model={self.ai_model}, tokens={self.total_tokens})>"

class KnowledgeGap(Base):
    """Model representing identified knowledge gaps for a user."""
    __tablename__ = "knowledge_gaps"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey('users.id'), nullable=False, index=True)
    concept_id = Column(PG_UUID(as_uuid=True), ForeignKey('concepts.id'), nullable=False, index=True)
    confidence_score = Column(Float, nullable=False)  # AI's confidence in the gap (0-1)
    first_detected = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    is_addressed = Column(Boolean, default=False, nullable=False)
    metadata_ = Column('metadata', JSONB, default=dict)  # For storing additional gap analysis data
    
    # Relationships
    user = relationship("User", back_populates="knowledge_gaps")
    concept = relationship("Concept")
    
    __table_args__ = (
        UniqueConstraint('user_id', 'concept_id', name='_user_concept_gap_uc'),
        CheckConstraint('confidence_score >= 0 AND confidence_score <= 1', name='valid_confidence_score'),
    )
    
    def __repr__(self):
        return f"<KnowledgeGap(user_id={self.user_id}, concept_id={self.concept_id}, confidence={self.confidence_score:.2f})>"
