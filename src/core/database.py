"""
Database configuration and session management for the Recursive AI Teacher application.

This module provides database connection management, session handling, and model registration
for SQLAlchemy ORM. It ensures proper database initialization and session lifecycle management.
"""
import logging
from contextlib import contextmanager
from typing import Generator, Optional

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, scoped_session, Session as SessionType

from .config import Config

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create database engine with connection pooling and other optimizations
engine = create_engine(
    Config.DATABASE_URI,
    pool_pre_ping=True,  # Enable connection liveness checks
    pool_size=5,         # Number of connections to keep open
    max_overflow=10,     # Number of connections to create beyond pool_size when needed
    pool_recycle=3600,   # Recycle connections after 1 hour
    pool_timeout=30,     # Wait up to 30 seconds for a connection from the pool
    echo=Config.SQL_ECHO  # Set to True to see SQL queries in logs
)

# Create thread-local session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=True
)

# Create scoped session factory for web applications
ScopedSession = scoped_session(SessionLocal)

# Create base class for all models
Base = declarative_base()

# Import all models to ensure they are registered with SQLAlchemy
# This must be done after Base is created and before init_db() is called
from .models.user_model import User, UserPreference, UserProgress, Role
from .models.knowledge_model import Concept, Problem, Tag, Example
from .models.learning_session_model import (
    LearningSession, Interaction, LearningPath, 
    AITeacherInteraction, KnowledgeGap
)

def init_db():
    """
    Initialize the database by creating all tables.
    
    This function should be called during application startup to ensure all
    database tables are created. It's safe to call this multiple times.
    """
    try:
        logger.info("Initializing database...")
        Base.metadata.create_all(bind=engine)
        logger.info("Database initialization completed successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}")
        raise

def get_db() -> Generator[SessionType, None, None]:
    """
    Dependency function for FastAPI to get a database session.
    
    Yields:
        Session: A SQLAlchemy database session
        
    Example:
        ```python
        def some_endpoint(db: Session = Depends(get_db)):
            # Use the database session
            users = db.query(User).all()
        ```
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@contextmanager
def get_db_session() -> Generator[SessionType, None, None]:
    """
    Context manager for database sessions.
    
    This provides a clean way to handle database sessions with automatic
    commit/rollback and proper resource cleanup.
    
    Yields:
        Session: A SQLAlchemy database session
        
    Example:
        ```python
        with get_db_session() as db:
            # Use the database session
            user = User(name="John Doe")
            db.add(user)
        # Session is automatically committed when the block exits
        ```
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Database error: {str(e)}")
        raise
    finally:
        session.close()

def get_db_connection():
    """
    Get a raw database connection from the connection pool.
    
    Returns:
        Connection: A raw SQLAlchemy connection object
        
    Note:
        The caller is responsible for closing the connection when done.
    """
    return engine.connect()

def get_scoped_session() -> SessionType:
    """
    Get a scoped session for use in web applications.
    
    Returns:
        Session: A scoped SQLAlchemy session
        
    Note:
        The session will be automatically removed when the web request ends.
    """
    return ScopedSession()

# Add event listeners for better debugging and performance monitoring
@event.listens_for(Engine, "before_cursor_execute")
def before_cursor_execute(conn, cursor, statement, params, context, executemany):
    """Log SQL queries for debugging purposes."""
    if Config.SQL_ECHO:
        logger.debug("Executing query: %s", statement)
        if params:
            logger.debug("Parameters: %r", params)

@event.listens_for(Engine, "handle_error")
def handle_error(context):
    """Log database errors."""
    logger.error("Database error: %s", str(context.original_exception))
