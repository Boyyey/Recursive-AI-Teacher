"""
SQLAlchemy models for user management.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum, JSON, ForeignKey, Table
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import declared_attr
import enum
import uuid

from ...core.database import Base
from ...core.config import Config

# Association table for many-to-many relationship between users and roles
user_roles = Table(
    'user_roles',
    Base.metadata,
    Column('user_id', String(36), ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
    Column('role_id', Integer, ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True)
)

class RoleName(enum.Enum):
    """User roles in the system."""
    LEARNER = "learner"
    TEACHER = "teacher"
    ADMIN = "admin"

class Role(Base):
    """
    Role model for role-based access control.
    """
    __tablename__ = 'roles'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(Enum(RoleName), unique=True, nullable=False)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationship
    users = relationship('User', secondary=user_roles, back_populates='roles')
    
    def __repr__(self):
        return f"<Role {self.name}>"

class User(Base):
    """         
    User model for authentication and user management.
    """
    __tablename__ = 'users'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    first_name = Column(String(50), nullable=True)
    last_name = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    last_login = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    roles = relationship('Role', secondary=user_roles, back_populates='users')
    preferences = relationship('UserPreference', uselist=False, back_populates='user')
    learning_sessions = relationship('LearningSession', back_populates='user')
    progress = relationship('UserProgress', uselist=False, back_populates='user')
    
    def __repr__(self):
        return f"<User {self.username}>"
    
    @property
    def full_name(self) -> str:
        """Return the full name of the user."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username
    
    def has_role(self, role_name: RoleName) -> bool:
        """Check if user has a specific role."""
        return any(role.name == role_name for role in self.roles)
    
    def is_admin(self) -> bool:
        """Check if user is an admin."""
        return self.has_role(RoleName.ADMIN)

class UserPreference(Base):
    """
    User preferences for learning and notifications.
    """
    __tablename__ = 'user_preferences'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False)
    
    # Learning preferences
    preferred_learning_style = Column(String(50), default='visual')  # visual, auditory, reading, kinesthetic
    difficulty_level = Column(String(20), default='medium')  # beginner, medium, advanced
    daily_goal_minutes = Column(Integer, default=30)
    
    # Notification preferences
    email_notifications = Column(Boolean, default=True)
    push_notifications = Column(Boolean, default=True)
    
    # UI preferences
    theme = Column(String(20), default='light')  # light, dark, system
    language = Column(String(10), default='en')
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationship
    user = relationship('User', back_populates='preferences')
    
    def __repr__(self):
        return f"<UserPreference user_id={self.user_id}>"

class UserProgress(Base):
    """
    Tracks user's learning progress.
    """
    __tablename__ = 'user_progress'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False)
    
    # Progress tracking
    total_learning_time = Column(Integer, default=0)  # in minutes
    streak_days = Column(Integer, default=0)
    last_activity = Column(DateTime(timezone=True), nullable=True)
    
    # Achievements
    achievements = Column(JSON, default=list)
    
    # Metadata
    metadata_ = Column('metadata', JSON, default=dict)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship('User', back_populates='progress')
    completed_concepts = relationship('ConceptProgress', back_populates='user_progress')
    completed_problems = relationship('ProblemAttempt', back_populates='user_progress')
    
    def __repr__(self):
        return f"<UserProgress user_id={self.user_id}>"
