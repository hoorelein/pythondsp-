import subprocess
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

T4_FILE = BASE_DIR / "T4.py"
TEST4_FILE = BASE_DIR / "TEST4.py"


def main():
    if not T4_FILE.exists():
        print("T4.py not found")
        input("Press Enter to exit...")
        return

    if not TEST4_FILE.exists():
        print("TEST4.py not found")
        input("Press Enter to exit...")
        return

    print("Running TEST4.py...\n")

    test_result = subprocess.run(
        [sys.executable, str(TEST4_FILE)],
        cwd=str(BASE_DIR)
    )

    print("\nStarting T4.py GUI...\n")

    subprocess.Popen(
        [sys.executable, str(T4_FILE)],
        cwd=str(BASE_DIR)
    )

    if test_result.returncode == 0:
        print("Test process finished.")
    else:
        print("Test process returned an error.")

    input("Press Enter to exit...")


if __name__ == "__main__":
    main()