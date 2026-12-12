 
import os


folder = os.path.dirname(os.path.abspath(__file__))


def ReadSignalFile(file_name):
    expected_indices = []
    expected_samples = []

    with open(file_name, 'r') as f:
        f.readline()
        f.readline()
        f.readline()

        line = f.readline()

        while line:
            L = line.strip()
            parts = L.split()

            if len(parts) >= 2:
                V1 = int(parts[0])
                V2 = float(parts[1])

                expected_indices.append(V1)
                expected_samples.append(V2)

                line = f.readline()
            else:
                break

    return expected_indices, expected_samples


def AddSignalSamplesAreEqual(
    userFirstSignal,
    userSecondSignal,
    Your_indices,
    Your_samples,
    output_file_path=""
):
    file_name = output_file_path

    if not file_name:
        if (
            userFirstSignal == 'Signal1.txt'
            and userSecondSignal == 'Signal2.txt'
        ):
            file_name = os.path.join(
                folder,
                "Signal1+Signal2.txt"
            )

        elif (
            userFirstSignal == 'Signal1.txt'
            and userSecondSignal == 'Signal3.txt'
        ):
            file_name = os.path.join(
                folder,
                "Signal1+Signal3.txt"
            )

    expected_indices, expected_samples = ReadSignalFile(file_name)

    if (
        len(expected_samples) != len(Your_samples)
        or len(expected_indices) != len(Your_indices)
    ):
        msg = (
            "Addition Test case failed, "
            "your signal have different length "
            "from the expected one"
        )

        print(msg)
        return False, msg

    for i in range(len(Your_indices)):
        if Your_indices[i] != expected_indices[i]:
            msg = (
                "Addition Test case failed, "
                "your signal have different indicies "
                "from the expected one"
            )

            print(msg)
            return False, msg

    for i in range(len(expected_samples)):
        if abs(Your_samples[i] - expected_samples[i]) < 0.01:
            continue

        else:
            msg = (
                "Addition Test case failed, "
                "your signal have different values "
                "from the expected one"
            )

            print(msg)
            return False, msg

    msg = "Addition Test case passed successfully"

    print(msg)
    return True, msg


def MultiplySignalByConst(
    User_Const,
    Your_indices,
    Your_samples,
    output_file_path=""
):
    file_name = output_file_path

    if not file_name:

        if User_Const == 5:
            file_name = os.path.join(
                folder,
                "MultiplySignalByConstant-Signal1 - by 5.txt"
            )

        elif User_Const == 10:
            file_name = os.path.join(
                folder,
                "MultiplySignalByConstant-Signal2 - by 10.txt"
            )

    expected_indices, expected_samples = ReadSignalFile(file_name)

    if (
        len(expected_samples) != len(Your_samples)
        or len(expected_indices) != len(Your_indices)
    ):
        msg = (
            f"Multiply by {User_Const} Test case failed, "
            "your signal have different length "
            "from the expected one"
        )

        print(msg)
        return False, msg

    for i in range(len(Your_indices)):
        if Your_indices[i] != expected_indices[i]:
            msg = (
                f"Multiply by {User_Const} Test case failed, "
                "your signal have different indicies "
                "from the expected one"
            )

            print(msg)
            return False, msg

    for i in range(len(expected_samples)):
        if abs(Your_samples[i] - expected_samples[i]) < 0.01:
            continue

        else:
            msg = (
                f"Multiply by {User_Const} Test case failed, "
                "your signal have different values "
                "from the expected one"
            )

            print(msg)
            return False, msg

    msg = (
        f"Multiply by {User_Const} "
        "Test case passed successfully"
    )

    print(msg)
    return True, msg


def SignalSamplesAreEqual(
    TaskName,
    output_file_name,
    Your_indices,
    Your_samples
):
    expected_indices, expected_samples = ReadSignalFile(
        output_file_name
    )

    if (
        len(expected_samples) != len(Your_samples)
        or len(expected_indices) != len(Your_indices)
    ):
        msg = (
            f"{TaskName} Test case failed, "
            "your signal have different length "
            "from the expected one"
        )

        print(msg)
        return False, msg

    for i in range(len(Your_indices)):
        if Your_indices[i] != expected_indices[i]:
            msg = (
                f"{TaskName} Test case failed, "
                "your signal have different indicies "
                "from the expected one"
            )

            print(msg)
            return False, msg

    for i in range(len(expected_samples)):
        if abs(Your_samples[i] - expected_samples[i]) < 0.01:
            continue

        else:
            msg = (
                f"{TaskName} Test case failed, "
                "your signal have different values "
                "from the expected one"
            )

            print(msg)
            return False, msg

    msg = f"{TaskName} Test case passed successfully"

    print(msg)
    return True, msg


def LoadSignal(file_name):
    file_path = os.path.join(
        folder,
        file_name
    )

    indices = []
    samples = []

    with open(file_path, 'r') as f:
        f.readline()
        f.readline()
        f.readline()

        line = f.readline()

        while line:
            parts = line.strip().split()

            if len(parts) >= 2:
                indices.append(int(parts[0]))
                samples.append(float(parts[1]))

                line = f.readline()
            else:
                break

    return indices, samples


def AddSignals(first_signal, second_signal):
    result = []

    for i in range(
        min(
            len(first_signal),
            len(second_signal)
        )
    ):
        result.append(
            first_signal[i] + second_signal[i]
        )

    return result


def MultiplySignal(signal, constant):
    result = []

    for sample in signal:
        result.append(
            sample * constant
        )

    return result


if __name__ == "__main__":

    Signal1_indices, Signal1_samples = LoadSignal(
        "Signal1.txt"
    )

    Signal2_indices, Signal2_samples = LoadSignal(
        "Signal2.txt"
    )

    Signal3_indices, Signal3_samples = LoadSignal(
        "Signal3.txt"
    )

    result = AddSignals(
        Signal1_samples,
        Signal2_samples
    )

    AddSignalSamplesAreEqual(
        "Signal1.txt",
        "Signal2.txt",
        Signal1_indices,
        result
    )

    result = AddSignals(
        Signal1_samples,
        Signal3_samples
    )

    AddSignalSamplesAreEqual(
        "Signal1.txt",
        "Signal3.txt",
        Signal1_indices,
        result
    )

    result = MultiplySignal(
        Signal1_samples,
        5
    )

    MultiplySignalByConst(
        5,
        Signal1_indices,
        result
    )

    result = MultiplySignal(
        Signal2_samples,
        10
    )

    MultiplySignalByConst(
        10,
        Signal2_indices,
        result
    )
 