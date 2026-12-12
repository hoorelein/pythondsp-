
from pathlib import Path

from T4 import (
    read_signal,
    moving_average,
    first_derivative,
    second_derivative,
    folding,
    shift_signal,
    convolution
)


BASE_DIR = Path(__file__).resolve().parent
TOLERANCE = 0.01


def compare_signals(actual_indices, actual_samples, expected_file):
    expected_path = BASE_DIR / expected_file

    if not expected_path.exists():
        print(f"File not found: {expected_file}")
        return False

    expected_indices, expected_samples = read_signal(expected_path)

    if len(actual_indices) != len(expected_indices):
        print("Failed: Different number of indices")
        print("Actual:", len(actual_indices))
        print("Expected:", len(expected_indices))
        return False

    if len(actual_samples) != len(expected_samples):
        print("Failed: Different number of samples")
        print("Actual:", len(actual_samples))
        print("Expected:", len(expected_samples))
        return False

    for i, (actual, expected) in enumerate(
        zip(actual_indices, expected_indices)
    ):
        if actual != expected:
            print(f"Failed: Index mismatch at position {i}")
            print("Actual:", actual)
            print("Expected:", expected)
            return False

    for i, (actual, expected) in enumerate(
        zip(actual_samples, expected_samples)
    ):
        if abs(actual - expected) >= TOLERANCE:
            print(f"Failed: Sample mismatch at position {i}")
            print("Actual:", actual)
            print("Expected:", expected)
            return False

    return True


def MovingAverageTest(input_file, expected_file, window_size):
    input_path = BASE_DIR / input_file

    if not input_path.exists():
        print(f"File not found: {input_file}")
        return False

    indices, samples = read_signal(input_path)

    result_indices, result_samples = moving_average(
        indices,
        samples,
        window_size
    )

    print(f"\nMoving Average Test: {input_file}")
    print("Window Size:", window_size)
    print("Actual Indices:", result_indices[:10])
    print("Actual Samples:", result_samples[:10])

    passed = compare_signals(
        result_indices,
        result_samples,
        expected_file
    )

    print(
        f"Moving Average: "
        f"{'Passed' if passed else 'Failed'}"
    )

    return passed


def DerivativeSignal():
    input_signal = [float(i) for i in range(1, 101)]
    input_indices = list(range(len(input_signal)))

    first_indices, first_result = first_derivative(
        input_indices,
        input_signal
    )

    second_indices, second_result = second_derivative(
        input_indices,
        input_signal
    )

    expected_first = [1.0] * 99
    expected_second = [0.0] * 98

    first_passed = (
        len(first_indices) == 99
        and len(first_result) == 99
        and all(
            abs(a - b) < TOLERANCE
            for a, b in zip(first_result, expected_first)
        )
    )

    second_passed = (
        len(second_indices) == 98
        and len(second_result) == 98
        and all(
            abs(a - b) < TOLERANCE
            for a, b in zip(second_result, expected_second)
        )
    )

    passed = first_passed and second_passed

    print(
        f"Derivative Signal: "
        f"{'Passed' if passed else 'Failed'}"
    )

    return passed


def Shift_Fold_Signal():
    input_path = BASE_DIR / "input_fold.txt"

    if not input_path.exists():
        print("File not found: input_fold.txt")
        return False

    indices, samples = read_signal(input_path)

    folded_indices, folded_samples = folding(
        indices,
        samples
    )

    fold_passed = compare_signals(
        folded_indices,
        folded_samples,
        "Output_fold.txt"
    )

    print(
        f"Folding: "
        f"{'Passed' if fold_passed else 'Failed'}"
    )

    positive_indices, positive_samples = shift_signal(
        folded_indices,
        folded_samples,
        500
    )

    positive_passed = compare_signals(
        positive_indices,
        positive_samples,
        "Output_ShifFoldedby500.txt"
    )

    print(
        f"Shift Folded by +500: "
        f"{'Passed' if positive_passed else 'Failed'}"
    )

    negative_indices, negative_samples = shift_signal(
        folded_indices,
        folded_samples,
        -500
    )

    negative_passed = compare_signals(
        negative_indices,
        negative_samples,
        "Output_ShiftFoldedby-500.txt"
    )

    print(
        f"Shift Folded by -500: "
        f"{'Passed' if negative_passed else 'Failed'}"
    )

    return (
        fold_passed
        and positive_passed
        and negative_passed
    )


def ConvolutionTest():
    input1_path = BASE_DIR / "Input_conv_Sig1.txt"
    input2_path = BASE_DIR / "Input_conv_Sig2.txt"

    if not input1_path.exists() or not input2_path.exists():
        print("Convolution input files not found")
        return False

    indices1, samples1 = read_signal(input1_path)
    indices2, samples2 = read_signal(input2_path)

    result_indices, result_samples = convolution(
        indices1,
        samples1,
        indices2,
        samples2
    )

    expected_indices = [-2, -1, 0, 1, 2, 3, 4, 5, 6]
    expected_samples = [1, 1, -1, 0, 0, 3, 3, 2, 1]

    if (
        len(result_indices) != len(expected_indices)
        or len(result_samples) != len(expected_samples)
    ):
        print("Convolution Test: Failed (different lengths)")
        return False

    for actual, expected in zip(result_indices, expected_indices):
        if actual != expected:
            print("Convolution Test: Failed (different indices)")
            return False

    for actual, expected in zip(result_samples, expected_samples):
        if abs(actual - expected) >= TOLERANCE:
            print("Convolution Test: Failed (different values)")
            return False

    print("Convolution Test: Passed")
    return True


def run_all_tests():
    print("\n========== DSP TASK 4 TESTS ==========\n")

    results = []

    results.append(
        MovingAverageTest(
            "input_fold.txt",
            "OutMovAvgTest1.txt",
            3
        )
    )

    results.append(
        MovingAverageTest(
            "input_fold.txt",
            "OutMovAvgTest2.txt",
            4
        )
    )

    results.append(DerivativeSignal())

    results.append(Shift_Fold_Signal())

    results.append(ConvolutionTest())

    print("\n========== FINAL RESULT ==========")

    if all(results):
        print("All Tests Passed Successfully")
        return True
    else:
        print("Some Tests Failed")
        return False


if __name__ == "__main__":
    run_all_tests()
