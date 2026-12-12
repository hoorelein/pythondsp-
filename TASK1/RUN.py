 
import subprocess
import sys
import os


folder = os.path.dirname(os.path.abspath(__file__))


subprocess.run(
    [sys.executable, "TEST.py"],
    cwd=folder
)

subprocess.run(
    [sys.executable, "T.py"],
    cwd=folder
)
 
