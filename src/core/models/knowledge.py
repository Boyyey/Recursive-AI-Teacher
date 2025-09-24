"""Knowledge graph models for the Recursive AI Teacher."""
from enum import Enum
from typing import Dict, List, Optional, Set, Any
import uuid
from datetime import datetime
from dataclasses import dataclass, field

from ..models.base import BaseModel


class DifficultyLevel(str, Enum):
    """Difficulty levels for concepts and problems."""
    BEGINNER = "beginner"
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    ADVANCED = "advanced"
    EXPERT = "expert"


class LearningStyle(str, Enum):
    """Different learning style preferences."""
    VISUAL = "visual"
    AUDITORY = "auditory"
    READ_WRITE = "read_write"
    KINESTHETIC = "kinesthetic"
    MIXED = "mixed"


class ConceptType(str, Enum):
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


@dataclass
class Concept(BaseModel):
    """Represents a concept in the knowledge graph."""
    
    name: str = ""
    description: str = ""
    concept_type: ConceptType = ConceptType.CONCEPT
    difficulty: DifficultyLevel = DifficultyLevel.BEGINNER
    prerequisites: List[str] = field(default_factory=list)  # List of concept IDs
    related_concepts: Dict[str, float] = field(default_factory=dict)  # concept_id -> relevance_score
    tags: List[str] = field(default_factory=list)
    examples: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert concept to dictionary."""
        data = super().to_dict()
        data.update({
            'name': self.name,
            'description': self.description,
            'concept_type': self.concept_type.value,
            'difficulty': self.difficulty.value,
            'prerequisites': self.prerequisites,
            'related_concepts': self.related_concepts,
            'tags': self.tags,
            'examples': self.examples,
            'metadata': self.metadata
        })
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Concept':
        """Create concept from dictionary."""
        concept = cls(
            id=data.get('id', str(uuid.uuid4())),
            name=data.get('name', ''),
            description=data.get('description', ''),
            concept_type=ConceptType(data.get('concept_type', ConceptType.CONCEPT.value)),
            difficulty=DifficultyLevel(data.get('difficulty', DifficultyLevel.BEGINNER.value)),
            prerequisites=data.get('prerequisites', []),
            related_concepts=data.get('related_concepts', {}),
            tags=data.get('tags', []),
            examples=data.get('examples', []),
            metadata=data.get('metadata', {})
        )
        concept.created_at = datetime.fromisoformat(data.get('created_at', datetime.utcnow().isoformat()))
        concept.updated_at = datetime.fromisoformat(data.get('updated_at', datetime.utcnow().isoformat()))
        return concept
    
    def add_prerequisite(self, concept_id: str) -> None:
        """Add a prerequisite concept."""
        if concept_id not in self.prerequisites:
            self.prerequisites.append(concept_id)
            self.updated_at = datetime.utcnow()
    
    def add_related_concept(self, concept_id: str, relevance: float = 0.5) -> None:
        """Add a related concept with a relevance score."""
        if 0 <= relevance <= 1.0:
            self.related_concepts[concept_id] = relevance
            self.updated_at = datetime.utcnow()
    
    def get_related_concepts_sorted(self) -> List[Dict[str, Any]]:
        """Get related concepts sorted by relevance."""
        return sorted(
            [{'concept_id': k, 'relevance': v} 
             for k, v in self.related_concepts.items()],
            key=lambda x: x['relevance'],
            reverse=True
        )


@dataclass
class Problem(BaseModel):
    """Represents a problem or exercise for learning a concept."""
    
    concept_id: str = ""
    question: str = ""
    solution: str = ""
    difficulty: DifficultyLevel = DifficultyLevel.EASY
    hints: List[str] = field(default_factory=list)
    explanation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert problem to dictionary."""
        data = super().to_dict()
        data.update({
            'concept_id': self.concept_id,
            'question': self.question,
            'solution': self.solution,
            'difficulty': self.difficulty.value,
            'hints': self.hints,
            'explanation': self.explanation,
            'metadata': self.metadata
        })
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Problem':
        """Create problem from dictionary."""
        problem = cls(
            id=data.get('id', str(uuid.uuid4())),
            concept_id=data.get('concept_id', ''),
            question=data.get('question', ''),
            solution=data.get('solution', ''),
            difficulty=DifficultyLevel(data.get('difficulty', DifficultyLevel.EASY.value)),
            hints=data.get('hints', []),
            explanation=data.get('explanation', ''),
            metadata=data.get('metadata', {})
        )
        problem.created_at = datetime.fromisoformat(data.get('created_at', datetime.utcnow().isoformat()))
        problem.updated_at = datetime.fromisoformat(data.get('updated_at', datetime.utcnow().isoformat()))
        return problem


@dataclass
class KnowledgeGraph:
    """Represents the complete knowledge graph of concepts and relationships."""
    
    concepts: Dict[str, Concept] = field(default_factory=dict)
    problems: Dict[str, Problem] = field(default_factory=dict)
    
    def add_concept(self, concept: Concept) -> None:
        """Add a concept to the knowledge graph."""
        self.concepts[concept.id] = concept
    
    def get_concept(self, concept_id: str) -> Optional[Concept]:
        """Get a concept by ID."""
        return self.concepts.get(concept_id)
    
    def add_problem(self, problem: Problem) -> None:
        """Add a problem to the knowledge graph."""
        self.problems[problem.id] = problem
    
    def get_problems_for_concept(self, concept_id: str) -> List[Problem]:
        """Get all problems for a concept."""
        return [p for p in self.problems.values() if p.concept_id == concept_id]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert knowledge graph to dictionary."""
        return {
            'concepts': {k: v.to_dict() for k, v in self.concepts.items()},
            'problems': {k: v.to_dict() for k, v in self.problems.items()}
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'KnowledgeGraph':
        """Create knowledge graph from dictionary."""
        kg = cls()
        
        # Add concepts
        for concept_data in data.get('concepts', {}).values():
            kg.add_concept(Concept.from_dict(concept_data))
        
        # Add problems
        for problem_data in data.get('problems', {}).values():
            kg.add_problem(Problem.from_dict(problem_data))
        
        return kg
    
    def to_json(self) -> str:
        """Convert knowledge graph to JSON string."""
        import json
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'KnowledgeGraph':
        """Create knowledge graph from JSON string."""
        import json
        return cls.from_dict(json.loads(json_str))
