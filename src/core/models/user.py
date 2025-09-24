"""User and learning progress models for the Recursive AI Teacher."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Dict, List, Optional, Set, Any
import uuid

from ..models.base import BaseModel
from .knowledge import DifficultyLevel, LearningStyle, Concept, Problem


class UserRole(str, Enum):
    """User roles in the system."""
    LEARNER = "learner"
    TEACHER = "teacher"
    ADMIN = "admin"


class LearningPreference:
    """User's learning preferences and styles."""
    
    def __init__(
        self,
        primary_style: LearningStyle = LearningStyle.MIXED,
        secondary_styles: List[LearningStyle] = None,
        preferred_difficulty: DifficultyLevel = DifficultyLevel.MEDIUM,
        daily_goal_minutes: int = 30,
        notification_enabled: bool = True,
        dark_mode: bool = True,
        metadata: Dict[str, Any] = None
    ):
        self.primary_style = primary_style
        self.secondary_styles = secondary_styles or []
        self.preferred_difficulty = preferred_difficulty
        self.daily_goal_minutes = daily_goal_minutes
        self.notification_enabled = notification_enabled
        self.dark_mode = dark_mode
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'primary_style': self.primary_style.value,
            'secondary_styles': [style.value for style in self.secondary_styles],
            'preferred_difficulty': self.preferred_difficulty.value,
            'daily_goal_minutes': self.daily_goal_minutes,
            'notification_enabled': self.notification_enabled,
            'dark_mode': self.dark_mode,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LearningPreference':
        return cls(
            primary_style=LearningStyle(data.get('primary_style', LearningStyle.MIXED.value)),
            secondary_styles=[LearningStyle(style) for style in data.get('secondary_styles', [])],
            preferred_difficulty=DifficultyLevel(data.get('preferred_difficulty', DifficultyLevel.MEDIUM.value)),
            daily_goal_minutes=data.get('daily_goal_minutes', 30),
            notification_enabled=data.get('notification_enabled', True),
            dark_mode=data.get('dark_mode', True),
            metadata=data.get('metadata', {})
        )


class UserProgress:
    """Tracks user's learning progress."""
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.completed_concepts: Set[str] = set()  # Set of concept IDs
        self.in_progress: Dict[str, float] = {}  # concept_id -> progress (0.0 to 1.0)
        self.completed_problems: Set[str] = set()  # Set of problem IDs
        self.attempted_problems: Dict[str, List[bool]] = {}  # problem_id -> list of attempt results (True/False)
        self.streak_days: int = 0
        self.last_activity: Optional[datetime] = None
        self.total_learning_time: int = 0  # in minutes
        self.achievements: List[str] = []
        self.metadata: Dict[str, Any] = {}
    
    def update_streak(self) -> None:
        """Update the user's learning streak."""
        now = datetime.utcnow()
        if self.last_activity:
            days_since_last_activity = (now.date() - self.last_activity.date()).days
            if days_since_last_activity == 1:
                self.streak_days += 1
            elif days_since_last_activity > 1:
                self.streak_days = 1
        else:
            self.streak_days = 1
        
        self.last_activity = now
    
    def add_completed_concept(self, concept_id: str) -> None:
        """Mark a concept as completed."""
        self.completed_concepts.add(concept_id)
        self.in_progress.pop(concept_id, None)
        self.update_streak()
    
    def update_concept_progress(self, concept_id: str, progress: float) -> None:
        """Update progress for a concept (0.0 to 1.0)."""
        if 0 <= progress <= 1.0:
            self.in_progress[concept_id] = progress
            if progress >= 1.0:
                self.add_completed_concept(concept_id)
            self.update_streak()
    
    def add_attempt(self, problem_id: str, is_correct: bool) -> None:
        """Record an attempt at a problem."""
        if problem_id not in self.attempted_problems:
            self.attempted_problems[problem_id] = []
        self.attempted_problems[problem_id].append(is_correct)
        self.update_streak()
    
    def add_learning_time(self, minutes: int) -> None:
        """Add to the total learning time."""
        if minutes > 0:
            self.total_learning_time += minutes
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'user_id': self.user_id,
            'completed_concepts': list(self.completed_concepts),
            'in_progress': self.in_progress,
            'completed_problems': list(self.completed_problems),
            'attempted_problems': self.attempted_problems,
            'streak_days': self.streak_days,
            'last_activity': self.last_activity.isoformat() if self.last_activity else None,
            'total_learning_time': self.total_learning_time,
            'achievements': self.achievements,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'UserProgress':
        progress = cls(user_id=data['user_id'])
        progress.completed_concepts = set(data.get('completed_concepts', []))
        progress.in_progress = data.get('in_progress', {})
        progress.completed_problems = set(data.get('completed_problems', []))
        progress.attempted_problems = {k: [bool(a) for a in v] 
                                      for k, v in data.get('attempted_problems', {}).items()}
        progress.streak_days = data.get('streak_days', 0)
        progress.last_activity = (datetime.fromisoformat(data['last_activity']) 
                                if data.get('last_activity') else None)
        progress.total_learning_time = data.get('total_learning_time', 0)
        progress.achievements = data.get('achievements', [])
        progress.metadata = data.get('metadata', {})
        return progress


class User(BaseModel):
    """User model for the learning platform."""
    
    def __init__(
        self,
        username: str,
        email: str,
        role: UserRole = UserRole.LEARNER,
        preferences: Optional[LearningPreference] = None,
        progress: Optional[UserProgress] = None,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.username = username
        self.email = email
        self.role = role
        self.preferences = preferences or LearningPreference()
        self.progress = progress or UserProgress(user_id=self.id)
        self.is_active = True
        self.last_login = None
        self.preferences_updated_at = datetime.utcnow()
    
    def update_preferences(self, new_prefs: Dict[str, Any]) -> None:
        """Update user preferences."""
        for key, value in new_prefs.items():
            if hasattr(self.preferences, key):
                setattr(self.preferences, key, value)
        self.preferences_updated_at = datetime.utcnow()
    
    def record_login(self) -> None:
        """Record user login time."""
        self.last_login = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            'username': self.username,
            'email': self.email,
            'role': self.role.value,
            'preferences': self.preferences.to_dict(),
            'progress': self.progress.to_dict(),
            'is_active': self.is_active,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'preferences_updated_at': self.preferences_updated_at.isoformat()
        })
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'User':
        user = cls(
            id=data.get('id', str(uuid.uuid4())),
            username=data['username'],
            email=data['email'],
            role=UserRole(data.get('role', UserRole.LEARNER.value)),
            preferences=LearningPreference.from_dict(data.get('preferences', {})),
            progress=UserProgress.from_dict(data.get('progress', {'user_id': data.get('id', str(uuid.uuid4()))}))
        )
        user.created_at = datetime.fromisoformat(data.get('created_at', datetime.utcnow().isoformat()))
        user.updated_at = datetime.fromisoformat(data.get('updated_at', datetime.utcnow().isoformat()))
        user.is_active = data.get('is_active', True)
        user.last_login = (datetime.fromisoformat(data['last_login']) 
                          if data.get('last_login') else None)
        user.preferences_updated_at = datetime.fromisoformat(
            data.get('preferences_updated_at', datetime.utcnow().isoformat()))
        return user
