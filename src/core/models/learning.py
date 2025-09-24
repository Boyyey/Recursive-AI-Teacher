"""Learning and teaching models for the Recursive AI Teacher."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Dict, List, Optional, Set, Any, Tuple
import uuid
import random
import numpy as np

from ..models.base import BaseModel
from .knowledge import Concept, Problem, DifficultyLevel, KnowledgeGraph
from .user import User, UserProgress, LearningPreference


class LearningSessionState(str, Enum):
    """Possible states of a learning session."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    PAUSED = "paused"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class TeachingStrategy(str, Enum):
    """Different teaching strategies the AI can employ."""
    SCAFFOLDING = "scaffolding"  # Break down complex topics into smaller steps
    SPACED_REPETITION = "spaced_repetition"  # Optimize review intervals
    ACTIVE_RECALL = "active_recall"  # Focus on testing knowledge
    EXPLANATION = "explanation"  # Focus on detailed explanations
    EXAMPLE_BASED = "example_based"  # Teach through examples
    PROBLEM_SOLVING = "problem_solving"  # Focus on problem-solving
    VISUAL_LEARNING = "visual_learning"  # Use diagrams and visual aids
    GAMIFICATION = "gamification"  # Use game-like elements


class LearningSession(BaseModel):
    """Represents a single learning session for a user."""
    
    def __init__(
        self,
        user_id: str,
        concept_id: str,
        teaching_strategies: List[TeachingStrategy] = None,
        max_duration: int = 30,  # in minutes
        **kwargs
    ):
        super().__init__(**kwargs)
        self.user_id = user_id
        self.concept_id = concept_id
        self.teaching_strategies = teaching_strategies or [TeachingStrategy.SCAFFOLDING]
        self.max_duration = max_duration
        self.state = LearningSessionState.NOT_STARTED
        self.start_time = None
        self.end_time = None
        self.time_spent = 0  # in seconds
        self.completed_activities = []  # List of activity IDs that were completed
        self.current_activity = None
        self.performance_metrics = {
            'correct_answers': 0,
            'incorrect_answers': 0,
            'hints_used': 0,
            'confidence_scores': []  # List of confidence scores (0-1)
        }
        self.metadata = {}
    
    def start(self) -> None:
        """Start the learning session."""
        self.state = LearningSessionState.IN_PROGRESS
        self.start_time = datetime.utcnow()
    
    def pause(self) -> None:
        """Pause the learning session."""
        if self.state == LearningSessionState.IN_PROGRESS:
            self.state = LearningSessionState.PAUSED
            self._update_time_spent()
    
    def resume(self) -> None:
        """Resume a paused learning session."""
        if self.state == LearningSessionState.PAUSED:
            self.state = LearningSessionState.IN_PROGRESS
            self.start_time = datetime.utcnow()  # Reset start time for the next segment
    
    def complete(self) -> None:
        """Mark the learning session as completed."""
        self.state = LearningSessionState.COMPLETED
        self._update_time_spent()
        self.end_time = datetime.utcnow()
    
    def abandon(self) -> None:
        """Mark the learning session as abandoned."""
        self.state = LearningSessionState.ABANDONED
        self._update_time_spent()
        self.end_time = datetime.utcnow()
    
    def _update_time_spent(self) -> None:
        """Update the time spent in the current session segment."""
        if self.start_time and self.state == LearningSessionState.IN_PROGRESS:
            self.time_spent += (datetime.utcnow() - self.start_time).total_seconds()
    
    def add_activity_result(
        self, 
        activity_id: str, 
        is_correct: bool, 
        confidence: float,
        hints_used: int = 0
    ) -> None:
        """Record the result of an activity in the session."""
        if activity_id not in self.completed_activities:
            self.completed_activities.append(activity_id)
        
        if is_correct:
            self.performance_metrics['correct_answers'] += 1
        else:
            self.performance_metrics['incorrect_answers'] += 1
        
        self.performance_metrics['hints_used'] += hints_used
        self.performance_metrics['confidence_scores'].append(max(0.0, min(1.0, confidence)))
    
    def get_success_rate(self) -> float:
        """Calculate the success rate of the session."""
        total = self.performance_metrics['correct_answers'] + self.performance_metrics['incorrect_answers']
        return self.performance_metrics['correct_answers'] / total if total > 0 else 0.0
    
    def get_average_confidence(self) -> float:
        """Calculate the average confidence score."""
        scores = self.performance_metrics['confidence_scores']
        return sum(scores) / len(scores) if scores else 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            'user_id': self.user_id,
            'concept_id': self.concept_id,
            'teaching_strategies': [s.value for s in self.teaching_strategies],
            'max_duration': self.max_duration,
            'state': self.state.value,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'time_spent': self.time_spent,
            'completed_activities': self.completed_activities,
            'current_activity': self.current_activity,
            'performance_metrics': self.performance_metrics,
            'metadata': self.metadata
        })
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LearningSession':
        session = cls(
            id=data.get('id', str(uuid.uuid4())),
            user_id=data['user_id'],
            concept_id=data['concept_id'],
            teaching_strategies=[TeachingStrategy(s) for s in data.get('teaching_strategies', [])],
            max_duration=data.get('max_duration', 30)
        )
        
        session.state = LearningSessionState(data.get('state', LearningSessionState.NOT_STARTED.value))
        session.start_time = (datetime.fromisoformat(data['start_time']) 
                            if data.get('start_time') else None)
        session.end_time = (datetime.fromisoformat(data['end_time']) 
                          if data.get('end_time') else None)
        session.time_spent = data.get('time_spent', 0)
        session.completed_activities = data.get('completed_activities', [])
        session.current_activity = data.get('current_activity')
        session.performance_metrics = data.get('performance_metrics', {
            'correct_answers': 0,
            'incorrect_answers': 0,
            'hints_used': 0,
            'confidence_scores': []
        })
        session.metadata = data.get('metadata', {})
        
        return session


class LearningPath:
    """Represents a personalized learning path for a user."""
    
    def __init__(
        self,
        user_id: str,
        knowledge_graph: KnowledgeGraph,
        user_progress: UserProgress,
        preferences: LearningPreference
    ):
        self.user_id = user_id
        self.knowledge_graph = knowledge_graph
        self.user_progress = user_progress
        self.preferences = preferences
        self.path = []  # List of concept IDs in learning order
        self.current_concept_index = 0
    
    def generate_path(self, target_concept_id: str = None) -> List[str]:
        """Generate a learning path to the target concept."""
        # If no target concept is specified, find the next concept to learn
        if not target_concept_id:
            target_concept_id = self._find_next_concept_to_learn()
            if not target_concept_id:
                return []
        
        # Get all prerequisites for the target concept
        all_prereqs = self._get_all_prerequisites(target_concept_id)
        
        # Filter out already completed concepts
        remaining_concepts = [c for c in all_prereqs 
                            if c not in self.user_progress.completed_concepts]
        
        # Add the target concept if not already completed
        if (target_concept_id not in self.user_progress.completed_concepts and 
            target_concept_id not in remaining_concepts):
            remaining_concepts.append(target_concept_id)
        
        # Sort concepts by difficulty and dependencies
        self.path = self._topological_sort(remaining_concepts)
        self.current_concept_index = 0
        
        return self.path
    
    def _find_next_concept_to_learn(self) -> Optional[str]:
        """Find the next concept the user should learn."""
        # Simple implementation: find a concept where all prerequisites are met
        for concept_id, concept in self.knowledge_graph.concepts.items():
            if (concept_id not in self.user_progress.completed_concepts and
                all(p in self.user_progress.completed_concepts 
                    for p in concept.prerequisites)):
                return concept_id
        return None
    
    def _get_all_prerequisites(self, concept_id: str, visited=None) -> List[str]:
        """Get all prerequisites for a concept, recursively."""
        if visited is None:
            visited = set()
        
        if concept_id in visited:
            return []
        
        concept = self.knowledge_graph.get_concept(concept_id)
        if not concept:
            return []
        
        visited.add(concept_id)
        all_prereqs = []
        
        for prereq_id in concept.prerequisites:
            if prereq_id not in self.user_progress.completed_concepts:
                all_prereqs.extend(self._get_all_prerequisites(prereq_id, visited))
                all_prereqs.append(prereq_id)
        
        return list(dict.fromkeys(all_prereqs))  # Remove duplicates while preserving order
    
    def _topological_sort(self, concept_ids: List[str]) -> List[str]:
        """Topologically sort concepts based on dependencies."""
        visited = set()
        temp_mark = set()
        result = []
        
        def visit(node_id: str) -> None:
            if node_id in temp_mark:
                return  # Not a DAG
            if node_id in visited:
                return
            
            temp_mark.add(node_id)
            concept = self.knowledge_graph.get_concept(node_id)
            if concept:
                for prereq_id in concept.prerequisites:
                    if prereq_id in concept_ids:  # Only consider prerequisites in our subset
                        visit(prereq_id)
            
            temp_mark.remove(node_id)
            visited.add(node_id)
            result.append(node_id)
        
        for concept_id in concept_ids:
            if concept_id not in visited:
                visit(concept_id)
        
        return result
    
    def get_next_concept(self) -> Optional[Tuple[Concept, float]]:
        """Get the next concept to learn and current progress."""
        if not self.path or self.current_concept_index >= len(self.path):
            return None
        
        concept_id = self.path[self.current_concept_index]
        concept = self.knowledge_graph.get_concept(concept_id)
        if not concept:
            return None
        
        # Calculate progress (0.0 to 1.0)
        progress = self.current_concept_index / len(self.path)
        
        return concept, progress
    
    def move_to_next_concept(self) -> bool:
        """Move to the next concept in the path."""
        if self.current_concept_index < len(self.path) - 1:
            self.current_concept_index += 1
            return True
        return False
    
    def get_progress(self) -> float:
        """Get the overall progress of the learning path (0.0 to 1.0)."""
        if not self.path:
            return 0.0
        return (self.current_concept_index + 1) / len(self.path)


class AITeacher:
    """The AI teacher that adapts to the user's learning style and progress."""
    
    def __init__(
        self,
        knowledge_graph: KnowledgeGraph,
        user: User,
        learning_session: Optional[LearningSession] = None
    ):
        self.knowledge_graph = knowledge_graph
        self.user = user
        self.learning_session = learning_session or LearningSession(
            user_id=user.id,
            concept_id=""  # Will be set when starting a session
        )
        self.learning_path = LearningPath(
            user_id=user.id,
            knowledge_graph=knowledge_graph,
            user_progress=user.progress,
            preferences=user.preferences
        )
    
    def start_teaching_session(self, concept_id: str) -> LearningSession:
        """Start a new teaching session for a concept."""
        self.learning_session = LearningSession(
            user_id=self.user.id,
            concept_id=concept_id,
            teaching_strategies=self._select_teaching_strategies()
        )
        self.learning_session.start()
        return self.learning_session
    
    def _select_teaching_strategies(self) -> List[TeachingStrategy]:
        """Select appropriate teaching strategies based on user preferences."""
        strategies = []
        
        # Always include scaffolding for structured learning
        strategies.append(TeachingStrategy.SCAFFOLDING)
        
        # Add strategies based on learning style
        if self.user.preferences.primary_style == LearningStyle.VISUAL:
            strategies.append(TeachingStrategy.VISUAL_LEARNING)
        elif self.user.preferences.primary_style == LearningStyle.AUDITORY:
            strategies.append(TeachingStrategy.EXPLANATION)
        elif self.user.preferences.primary_style == LearningStyle.KINESTHETIC:
            strategies.append(TeachingStrategy.PROBLEM_SOLVING)
        
        # Add spaced repetition for better retention
        strategies.append(TeachingStrategy.SPACED_REPETITION)
        
        # Add gamification if the user has shown to respond well to it
        if self.user.progress.metadata.get('responds_well_to_gamification', True):
            strategies.append(TeachingStrategy.GAMIFICATION)
        
        return list(dict.fromkeys(strategies))  # Remove duplicates
    
    def generate_problem(
        self,
        concept_id: str,
        difficulty: Optional[DifficultyLevel] = None
    ) -> Problem:
        """Generate a problem for the given concept and difficulty."""
        if not difficulty:
            difficulty = self._determine_appropriate_difficulty()
        
        # In a real implementation, this would use an LLM to generate the problem
        # For now, we'll return a placeholder
        problem = Problem(
            concept_id=concept_id,
            question=f"Explain the concept of {concept_id} in your own words.",
            solution="This is a placeholder solution.",
            difficulty=difficulty,
            hints=[
                f"Think about the key aspects of {concept_id}.",
                f"How would you explain {concept_id} to a beginner?",
                "Consider providing an example to illustrate the concept."
            ],
            explanation=f"This is a detailed explanation of {concept_id} that would be generated by the AI."
        )
        
        return problem
    
    def _determine_appropriate_difficulty(self) -> DifficultyLevel:
        """Determine the appropriate difficulty level for the next problem."""
        # Simple implementation: start with user's preferred difficulty
        # and adjust based on performance
        
        # Get user's success rate
        total_attempts = (
            self.user.progress.performance_metrics.get('correct_answers', 0) +
            self.user.progress.performance_metrics.get('incorrect_answers', 0)
        )
        
        if total_attempts == 0:
            return self.user.preferences.preferred_difficulty
        
        success_rate = (
            self.user.progress.performance_metrics.get('correct_answers', 0) / 
            total_attempts
        )
        
        # Adjust difficulty based on success rate
        current_diff = self.user.preferences.preferred_difficulty
        difficulties = list(DifficultyLevel)
        current_index = difficulties.index(current_diff)
        
        if success_rate > 0.8 and current_index < len(difficulties) - 1:
            # Increase difficulty if doing well
            return difficulties[current_index + 1]
        elif success_rate < 0.4 and current_index > 0:
            # Decrease difficulty if struggling
            return difficulties[current_index - 1]
        else:
            # Keep current difficulty
            return current_diff
    
    def evaluate_response(
        self,
        problem_id: str,
        user_response: str,
        concept_id: str
    ) -> Dict[str, Any]:
        """Evaluate a user's response to a problem."""
        # In a real implementation, this would use an LLM to evaluate the response
        # For now, we'll return a placeholder evaluation
        
        # This is a simplified evaluation - in reality, you'd want to:
        # 1. Compare the response to the expected solution
        # 2. Check for key concepts and understanding
        # 3. Provide detailed feedback
        
        is_correct = len(user_response.split()) > 5  # Very simple check
        confidence = min(1.0, len(user_response) / 100)  # Simple confidence metric
        
        feedback = {
            'is_correct': is_correct,
            'confidence': confidence,
            'score': 0.8 if is_correct else 0.2,  # Example score
            'feedback': "Your response shows good understanding of the concept." if is_correct 
                       else "Try to provide more details in your response.",
            'suggested_resources': [
                f"Review the concept of {concept_id} in the materials.",
                "Try solving more practice problems on this topic."
            ]
        }
        
        # Update user progress
        self.user.progress.record_attempt(problem_id, is_correct, confidence)
        
        return feedback
    
    def generate_study_plan(self, target_concept_id: str) -> Dict[str, Any]:
        """Generate a personalized study plan to learn the target concept."""
        # Generate the learning path
        self.learning_path.generate_path(target_concept_id)
        
        # Estimate time required
        total_concepts = len(self.learning_path.path)
        time_per_concept = 30  # minutes
        total_time = total_concepts * time_per_concept
        
        # Generate a timeline
        study_plan = {
            'target_concept': target_concept_id,
            'total_concepts': total_concepts,
            'estimated_hours': total_time / 60,
            'concepts': [],
            'timeline': []
        }
        
        # Add each concept in the learning path
        for i, concept_id in enumerate(self.learning_path.path):
            concept = self.knowledge_graph.get_concept(concept_id)
            if concept:
                study_plan['concepts'].append({
                    'id': concept.id,
                    'name': concept.name,
                    'difficulty': concept.difficulty.value,
                    'estimated_time_minutes': time_per_concept,
                    'prerequisites': [
                        {
                            'id': prereq_id,
                            'name': self.knowledge_graph.get_concept(prereq_id).name
                        }
                        for prereq_id in concept.prerequisites
                        if prereq_id in self.knowledge_graph.concepts
                    ]
                })
        
        # Generate a suggested study schedule (2 concepts per day)
        concepts_per_day = 2
        current_day = 1
        
        for i in range(0, len(study_plan['concepts']), concepts_per_day):
            day_concepts = study_plan['concepts'][i:i+concepts_per_day]
            study_plan['timeline'].append({
                'day': current_day,
                'concepts': [c['name'] for c in day_concepts],
                'estimated_time_minutes': sum(c['estimated_time_minutes'] for c in day_concepts)
            })
            current_day += 1
        
        return study_plan
