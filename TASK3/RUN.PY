
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

t3 = BASE_DIR / "T3.py"
test3 = BASE_DIR / "TEST3.py"

if not t3.exists() or not test3.exists():
    print("T3.py or TEST3.py not found!")
    input("Press Enter to exit...")
    sys.exit()

print("Starting T3.py...")
subprocess.Popen([sys.executable, str(t3)], cwd=str(BASE_DIR))

print("Starting TEST3.py...")
subprocess.Popen([sys.executable, "-u", str(test3)], cwd=str(BASE_DIR))

print("Both files have been started.")
input("Press Enter to exit...")
