"""
WSGI configuration for PythonAnywhere deployment
This file should be uploaded to your PythonAnywhere account
"""

import sys
import os
from pathlib import Path

# Add your project directory to the sys.path
project_home = '/home/HeroIsokov/talaffuz-bot'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Load environment variables
from dotenv import load_dotenv
env_path = Path(project_home) / '.env'
load_dotenv(dotenv_path=env_path)

# Import the application
from bot import create_app

# Create the application
application = create_app()