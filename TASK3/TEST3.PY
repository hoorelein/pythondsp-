
import math


def SignalComapreAmplitude(SignalInput=[], SignalOutput=[]):
    if len(SignalInput) != len(SignalOutput):
        return False

    for i in range(len(SignalInput)):
        if abs(SignalInput[i] - SignalOutput[i]) > 0.001:
            return False

    return True


def RoundPhaseShift(P):
    return float(P % (2 * math.pi))


def SignalComaprePhaseShift(SignalInput=[], SignalOutput=[]):
    if len(SignalInput) != len(SignalOutput):
        return False

    for i in range(len(SignalInput)):
        A = round(RoundPhaseShift(SignalInput[i]), 4)
        B = round(RoundPhaseShift(SignalOutput[i]), 4)

        if abs(A - B) > 0.0001:
            return False

    return True


def read_dft_output(file_path):
    amplitudes = []
    phases = []

    with open(file_path, "r", encoding="utf-8") as file:
        file.readline()
        file.readline()
        file.readline()

        for line in file:
            parts = line.strip().split()

            if len(parts) >= 2:
                amplitude = float(parts[0].rstrip("fF"))
                phase = float(parts[1].rstrip("fF"))

                amplitudes.append(amplitude)
                phases.append(phase)

    return amplitudes, phases


def test_dft(output_file, expected_amplitudes, expected_phases):
    amplitudes, phases = read_dft_output(output_file)

    amplitude_result = SignalComapreAmplitude(
        expected_amplitudes, amplitudes
    )

    phase_result = SignalComaprePhaseShift(
        expected_phases, phases
    )

    if amplitude_result and phase_result:
        print("Test case passed successfully")
        return True
    else:
        if not amplitude_result:
            print("Test case failed: Amplitude mismatch")

        if not phase_result:
            print("Test case failed: Phase mismatch")

        return False


if __name__ == "__main__":
    expected_amplitudes = [
        64,
        20.9050074380220,
        11.3137084989848,
        8.65913760233915,
        8,
        8.65913760233915,
        11.3137084989848,
        20.9050074380220
    ]

    expected_phases = [
        0,
        1.96349540849362,
        2.35619449019235,
        2.74889357189107,
        -math.pi,
        -2.74889357189107,
        -2.35619449019235,
        -1.96349540849362
    ]

    test_dft(
        "Output_signal_DFT.txt",
        expected_amplitudes,
        expected_phases
    )
