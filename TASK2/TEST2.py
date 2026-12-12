 
import os
from T2 import (
    read_signal,
    subtraction,
    squaring,
    normalization,
    accumulation,
    quantize,
    quantization_test1_data,
    quantization_test2_data
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def find_file(keyword):
    for name in os.listdir(BASE_DIR):
        if keyword.lower() in name.lower() and name.lower().endswith(".txt"):
            return os.path.join(BASE_DIR, name)

    raise FileNotFoundError(
        f"No file found containing: {keyword}"
    )


def read_expected(file_name):
    values = []

    with open(file_name, "r") as f:
        lines = f.readlines()[3:]

    for line in lines:
        parts = line.split()

        if not parts:
            continue

        try:
            values.append(float(parts[-1]))
        except ValueError:
            continue

    return values


def compare_signals(test_name, actual, expected_file):
    expected = read_expected(expected_file)

    if len(actual) != len(expected):
        print(f"{test_name}: FAILED - Different lengths")
        print(f"Expected: {len(expected)}, Actual: {len(actual)}")
        return False

    for i, (a, e) in enumerate(zip(actual, expected)):
        if abs(float(a) - e) >= 0.01:
            print(f"{test_name}: FAILED - Mismatch at index {i}")
            print(f"Expected: {e}, Actual: {a}")
            return False

    print(f"{test_name}: PASSED")
    return True


def read_input(file_name):
    return read_signal(os.path.join(BASE_DIR, file_name))


def test_normalization():
    signal1 = read_input("Signal1.txt")
    signal2 = read_input("Signal2.txt")

    result1 = normalization(signal1, -1, 1)
    result2 = normalization(signal2, 0, 1)

    compare_signals(
        "Normalize Signal 1 (-1 to 1)",
        result1,
        find_file("normalize of signal 1")
    )

    compare_signals(
        "Normalize Signal 2 (0 to 1)",
        result2,
        find_file("normlize signal 2")
    )


def test_accumulation():
    signal1 = read_input("Signal1.txt")
    result = accumulation(signal1)

    compare_signals(
        "Accumulation Signal 1",
        result,
        find_file("output accumulation for signal1")
    )


def test_squaring():
    signal1 = read_input("Signal1.txt")
    result = squaring(signal1)

    compare_signals(
        "Squaring Signal 1",
        result,
        find_file("output squaring signal 1")
    )


def test_subtraction():
    signal1 = read_input("Signal1.txt")
    signal2 = read_input("Signal2.txt")
    signal3 = read_input("signal3.txt")

    result1 = subtraction(signal2, signal1)
    result2 = subtraction(signal3, signal1)

    compare_signals(
        "Signal 1 - Signal 2",
        result1,
        find_file("signal1-signal2")
    )

    compare_signals(
        "Signal 1 - Signal 3",
        result2,
        find_file("signal1-signal3")
    )


def QuantizationTest1(file_name, Your_EncodedValues, Your_QuantizedValues):
    expected_encoded = []
    expected_quantized = []

    with open(file_name, "r") as f:
        lines = f.readlines()[3:]

    for line in lines:
        parts = line.split()

        if len(parts) == 2:
            expected_encoded.append(parts[0])
            expected_quantized.append(float(parts[1]))

    if len(Your_EncodedValues) != len(expected_encoded):
        print("QuantizationTest1: FAILED - Different lengths")
        return False

    if len(Your_QuantizedValues) != len(expected_quantized):
        print("QuantizationTest1: FAILED - Different lengths")
        return False

    for actual, expected in zip(Your_EncodedValues, expected_encoded):
        if str(actual) != expected:
            print("QuantizationTest1: FAILED - Encoded values mismatch")
            return False

    for actual, expected in zip(Your_QuantizedValues, expected_quantized):
        if abs(float(actual) - expected) >= 0.01:
            print("QuantizationTest1: FAILED - Quantized values mismatch")
            return False

    print("QuantizationTest1: PASSED")
    return True


def QuantizationTest2(
    file_name,
    Your_IntervalIndices,
    Your_EncodedValues,
    Your_QuantizedValues,
    Your_SampledError
):
    expected_indices = []
    expected_encoded = []
    expected_quantized = []
    expected_error = []

    with open(file_name, "r") as f:
        lines = f.readlines()[3:]

    for line in lines:
        parts = line.split()

        if len(parts) == 4:
            expected_indices.append(int(parts[0]))
            expected_encoded.append(parts[1])
            expected_quantized.append(float(parts[2]))
            expected_error.append(float(parts[3]))

    collections = [
        (Your_IntervalIndices, expected_indices),
        (Your_EncodedValues, expected_encoded),
        (Your_QuantizedValues, expected_quantized),
        (Your_SampledError, expected_error)
    ]

    for actual, expected in collections:
        if len(actual) != len(expected):
            print("QuantizationTest2: FAILED - Different lengths")
            return False

    for actual, expected in zip(Your_IntervalIndices, expected_indices):
        if int(actual) != expected:
            print("QuantizationTest2: FAILED - Interval indices mismatch")
            return False

    for actual, expected in zip(Your_EncodedValues, expected_encoded):
        if str(actual) != expected:
            print("QuantizationTest2: FAILED - Encoded values mismatch")
            return False

    for actual, expected in zip(Your_QuantizedValues, expected_quantized):
        if abs(float(actual) - expected) >= 0.01:
            print("QuantizationTest2: FAILED - Quantized values mismatch")
            return False

    for actual, expected in zip(Your_SampledError, expected_error):
        if abs(float(actual) - expected) >= 0.01:
            print("QuantizationTest2: FAILED - Sampled error mismatch")
            return False

    print("QuantizationTest2: PASSED")
    return True


def test_quantization():
    quan1_input = os.path.join(BASE_DIR, "Quan1_input.txt")
    quan1_output = os.path.join(BASE_DIR, "Quan1_Out.txt")

    quan2_input = os.path.join(BASE_DIR, "Quan2_input.txt")
    quan2_output = os.path.join(BASE_DIR, "Quan2_Out.txt")

    signal1 = quantization_test1_data(quan1_input)
    _, encoded1, quantized1, _ = quantize(signal1, 8)

    signal2 = quantization_test2_data(quan2_input)
    indices2, encoded2, quantized2, error2 = quantize(signal2, 4)

    print("Quantization Test Case 1")
    QuantizationTest1(quan1_output, encoded1, quantized1)

    print("Quantization Test Case 2")
    QuantizationTest2(
        quan2_output,
        indices2,
        encoded2,
        quantized2,
        error2
    )


def run_tests():
    tests = [
        ("Normalization", test_normalization),
        ("Accumulation", test_accumulation),
        ("Squaring", test_squaring),
        ("Subtraction", test_subtraction),
        ("Quantization", test_quantization)
    ]

    for name, test in tests:
        print(f"\n--- {name} ---")

        try:
            test()
        except FileNotFoundError as e:
            print(f"{name}: FAILED - File not found: {e.filename}")
        except Exception as e:
            print(f"{name}: FAILED - {e}")


if __name__ == "__main__":
    run_tests()
 
