import sys
import unittest

import TEST6
import T6


def main():
    print("=" * 60)
    print("Running all unit tests for FIR Filter project...")
    print("=" * 60)
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(TEST6)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    print("=" * 60)
    if result.wasSuccessful():
        print("All tests passed. Launching GUI...")
        print("=" * 60)
        T6.main()
    else:
        print("Some tests failed. GUI will not be launched.")
        print(f"Failures: {len(result.failures)}")
        print(f"Errors  : {len(result.errors)}")
        print("=" * 60)
        sys.exit(1)


if __name__ == "__main__":
    main()
