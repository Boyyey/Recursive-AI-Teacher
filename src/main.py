"""
Recursive AI Teacher - Main Application Entry Point

This module initializes and runs the Recursive AI Teacher application.
"""

import os
import logging
from pathlib import Path

from .api import create_app
from .core.config import Config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(Config.BASE_DIR / 'logs' / 'app.log')
    ]
)

def ensure_directories():
    """Ensure all required directories exist."""
    # Create logs directory if it doesn't exist
    logs_dir = Config.BASE_DIR / 'logs'
    logs_dir.mkdir(exist_ok=True)
    
    # Create data directory if it doesn't exist
    data_dir = Config.BASE_DIR / 'data'
    data_dir.mkdir(exist_ok=True)

if __name__ == '__main__':
    # Ensure required directories exist
    ensure_directories()
    
    # Create and run the application
    app = create_app()
    
    # Log application startup
    app.logger.info("Starting Recursive AI Teacher application...")
    
    # Run the application
    app.run(
        host=os.getenv('HOST', '0.0.0.0'),
        port=int(os.getenv('PORT', 5000)),
        debug=Config.DEBUG
    )
