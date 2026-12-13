import os, sys, tempfile
from pathlib import Path

# Use a throwaway database; must be set before the app module is imported.
os.environ['SD_DB'] = os.path.join(tempfile.mkdtemp(), 'test.db')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
