# The shared model calls (llm.py) under the name by which the scripts of the study load them. The scripts are frozen, so the name stays.
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import llm
