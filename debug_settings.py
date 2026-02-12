import sys
import os

# Add current directory to path
sys.path.append(os.getcwd())

try:
    from config.settings import get_settings
    print("Attempting to load settings...")
    s = get_settings()
    print("Settings loaded successfully!")
    print(f"Environment: {s.environment}")
except Exception as e:
    print(f"Error loading settings: {e}")
    import traceback
    traceback.print_exc()
