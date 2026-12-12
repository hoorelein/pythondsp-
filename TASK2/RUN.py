 
import subprocess
import sys
import os


folder = os.path.dirname(os.path.abspath(__file__))


subprocess.run(
    [sys.executable, "TEST2.py"],
    cwd=folder
)

subprocess.run(
    [sys.executable, "T2.py"],
    cwd=folder
)
 
