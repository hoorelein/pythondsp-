
from pathlib import Path

import numpy as np

from T5 import (
    normalized_cross_correlation,
    normalized_auto_correlation,
    normalized_periodic_cross_correlation,
    time_delay_analysis
)


BASE_DIR = Path(__file__).resolve().parent
TOLERANCE = 0.01


def read_signal(filename):

    indices = []
    samples = []

    with open(filename, "r") as file:
        for line in file:

            parts = line.replace(",", " ").split()

            if len(parts) < 2:
                continue

            try:
                indices.append(float(parts[0]))
                samples.append(float(parts[1]))
            except ValueError:
                continue

    if not samples:
        raise ValueError(f"Invalid signal file: {filename}")

    return np.array(indices), np.array(samples)


def find_file(*names):

    for name in names:
        path = BASE_DIR / name

        if path.exists():
            return path

    return None


def compare_signals(actual_indices, actual_samples, expected_file):

    expected_path = find_file(expected_file)

    if expected_path is None:
        print(f"File not found: {expected_file}")
        return False

    expected_indices, expected_samples = read_signal(expected_path)

    if len(actual_indices) != len(expected_indices):
        print("Different number of indices.")
        print("Actual:", len(actual_indices))
        print("Expected:", len(expected_indices))
        return False

    if len(actual_samples) != len(expected_samples):
        print("Different number of samples.")
        print("Actual:", len(actual_samples))
        print("Expected:", len(expected_samples))
        return False

    indices_match = np.allclose(
        actual_indices,
        expected_indices,
        atol=TOLERANCE,
        rtol=0
    )

    samples_match = np.allclose(
        actual_samples,
        expected_samples,
        atol=TOLERANCE,
        rtol=0
    )

    if not indices_match:
        print("Actual indices:")
        print(actual_indices)
        print("Expected indices:")
        print(expected_indices)

    if not samples_match:
        print("Actual samples:")
        print(actual_samples)
        print("Expected samples:")
        print(expected_samples)

    return indices_match and samples_match


def CrossCorrelationTest():

    file1 = find_file(
        "Corr_input_signal1.txt",
        "Corr_input signal1.txt"
    )

    file2 = find_file(
        "Corr_input_signal2.txt",
        "Corr_input signal2.txt"
    )

    if file1 is None or file2 is None:
        print("Cross-Correlation input files not found.")
        return False

    _, x = read_signal(file1)
    _, y = read_signal(file2)

    lags, result = normalized_cross_correlation(x, y)

    passed = compare_signals(
        lags,
        result,
        "CorrOutput.txt"
    )

    print(
        f"Normalized Cross-Correlation: "
        f"{'Passed' if passed else 'Failed'}"
    )

    return passed


def AutoCorrelationTest():

    file1 = find_file(
        "Corr_input_signal1.txt",
        "Corr_input signal1.txt"
    )

    if file1 is None:
        print("Auto-Correlation input file not found.")
        return False

    _, x = read_signal(file1)

    lags, result = normalized_auto_correlation(x)

    zero_index = len(x) - 1

    passed = (
        len(lags) == 2 * len(x) - 1
        and len(result) == 2 * len(x) - 1
        and lags[zero_index] == 0
        and abs(result[zero_index] - 1.0) < TOLERANCE
        and np.all(np.abs(result) <= 1.0 + TOLERANCE)
        and np.allclose(result, result[::-1], atol=TOLERANCE)
    )

    print(
        f"Normalized Auto-Correlation: "
        f"{'Passed' if passed else 'Failed'}"
    )

    return passed


def PeriodicDifferentLengthTest():

    x = [1.0, 2.0, 3.0]
    y = [1.0, 2.0, 3.0, 4.0]

    lags, result = normalized_periodic_cross_correlation(x, y)

    passed = (
        len(lags) == 12
        and len(result) == 12
        and np.array_equal(lags, np.arange(12))
        and np.all(np.abs(result) <= 1.0 + TOLERANCE)
    )

    print(
        f"Periodic Signals (different lengths): "
        f"{'Passed' if passed else 'Failed'}"
    )

    return passed


def TimeDelayTest():

    Ts = 0.5

    x = [1.0, 2.0, 3.0, 0.0, 0.0, 0.0]

    delayed = [0.0, 0.0, 1.0, 2.0, 3.0, 0.0]

    delay1, lag1, _, _ = time_delay_analysis(
        x,
        delayed,
        Ts
    )

    delay2, lag2, _, _ = time_delay_analysis(
        delayed,
        x,
        Ts
    )

    first_passed = (
        lag1 == 2
        and abs(delay1 - 1.0) < TOLERANCE
    )

    second_passed = (
        lag2 == -2
        and abs(delay2 + 1.0) < TOLERANCE
    )

    passed = first_passed and second_passed

    print(
        f"Time Delay Analysis: "
        f"{'Passed' if passed else 'Failed'}"
    )

    return passed


def run_all_tests():

    print("\n========== DSP TASK 5 TESTS ==========\n")

    tests = [
        CrossCorrelationTest,
        AutoCorrelationTest,
        PeriodicDifferentLengthTest,
        TimeDelayTest
    ]

    results = []

    for test in tests:

        try:
            results.append(test())

        except Exception as error:
            results.append(False)
            print(f"{test.__name__} Error: {error}")

    passed_count = sum(results)
    total_count = len(results)

    print("\n========== FINAL RESULT ==========")
    print(f"Passed: {passed_count}/{total_count}")

    if all(results):
        print("All Tests Passed Successfully")
    else:
        print("Some Tests Failed")


if __name__ == "__main__":
    run_all_tests()
