import subprocess
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

T5_FILE = BASE_DIR / "T5.py"
TEST5_FILE = BASE_DIR / "TEST5.py"


def main():
    if not T5_FILE.exists():
        print("T5.py not found")
        input("Press Enter to exit...")
        return

    if not TEST5_FILE.exists():
        print("TEST5.py not found")
        input("Press Enter to exit...")
        return

    print("Running TEST5.py...\n")

    test_result = subprocess.run(
        [sys.executable, str(TEST5_FILE)],
        cwd=str(BASE_DIR)
    )

    print("\nStarting T5.py GUI...\n")

    subprocess.Popen(
        [sys.executable, str(T5_FILE)],
        cwd=str(BASE_DIR)
    )

    if test_result.returncode == 0:
        print("Test process finished.")
    else:
        print("Test process returned an error.")

    input("Press Enter to exit...")


if __name__ == "__main__":
    main()
