
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from math import gcd, sqrt
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


def read_signal(file_path):
    with open(file_path, "r") as file:
        lines = [line.strip() for line in file if line.strip()]

    parsed_lines = []

    for line in lines:
        parts = line.replace(",", " ").split()

        try:
            values = [float(part) for part in parts]
            parsed_lines.append(values)
        except ValueError:
            continue

    if not parsed_lines:
        raise ValueError("The selected file contains no valid signal data.")

    if all(len(line) == 1 for line in parsed_lines):
        samples = [line[0] for line in parsed_lines]
        indices = list(range(len(samples)))
        return np.array(indices), np.array(samples)

    data_lines = [line for line in parsed_lines if len(line) >= 2]

    if not data_lines:
        raise ValueError("Invalid signal file format.")

    if len(parsed_lines) >= 4:
        if all(len(line) == 1 for line in parsed_lines[:3]):
            try:
                declared_count = int(parsed_lines[2][0])
                remaining_lines = parsed_lines[3:]

                if len(remaining_lines) == declared_count:
                    data_lines = remaining_lines
            except (ValueError, IndexError):
                pass

    indices = []
    samples = []

    for line in data_lines:
        indices.append(line[0])
        samples.append(line[1])

    return np.array(indices), np.array(samples, dtype=float)


def normalized_cross_correlation(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)

    if len(x) == 0 or len(y) == 0:
        raise ValueError("Signals must not be empty.")

    if len(x) != len(y):
        raise ValueError("Signals must have the same length.")

    denominator = sqrt(np.sum(x ** 2) * np.sum(y ** 2))

    if denominator == 0:
        raise ValueError("Cannot normalize a zero-energy signal.")

    length = len(x)
    lags = np.arange(length)
    correlation = np.zeros(length)

    for shift in range(length):
        total = 0

        for n in range(length):
            total += x[n] * y[(n + shift) % length]

        correlation[shift] = total / denominator

    return lags, correlation


def normalized_auto_correlation(x):
    x = np.asarray(x, dtype=float)

    if len(x) == 0:
        raise ValueError("Signal must not be empty.")

    denominator = np.sum(x ** 2)

    if denominator == 0:
        raise ValueError("Cannot normalize a zero-energy signal.")

    length = len(x)
    lags = np.arange(-(length - 1), length)
    correlation = np.zeros(len(lags))

    for i, lag in enumerate(lags):
        total = 0

        for n in range(length):
            m = n + lag

            if 0 <= m < length:
                total += x[n] * x[m]

        correlation[i] = total / denominator

    return lags, correlation


def normalized_periodic_cross_correlation(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)

    if len(x) == 0 or len(y) == 0:
        raise ValueError("Signals must not be empty.")

    length = len(x) * len(y) // gcd(len(x), len(y))

    repeated_x = np.tile(x, length // len(x))
    repeated_y = np.tile(y, length // len(y))

    denominator = sqrt(
        np.sum(repeated_x ** 2) * np.sum(repeated_y ** 2)
    )

    if denominator == 0:
        raise ValueError("Cannot normalize a zero-energy signal.")

    lags = np.arange(length)
    correlation = np.zeros(length)

    for shift in range(length):
        total = 0

        for n in range(length):
            total += repeated_x[n] * repeated_y[(n + shift) % length]

        correlation[shift] = total / denominator

    return lags, correlation
def time_delay(x, y, Ts):
     
    lags, r = normalized_cross_correlation(x, y)

    best = int(np.argmax(r))
    length = len(lags)

    
    best_lag = best if best <= length // 2 else best - length

    return best_lag * Ts, best_lag, lags, r


def time_delay_analysis(x, y, Ts, tie_tolerance=1e-10):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)

    try:
        Ts = float(Ts)
    except (TypeError, ValueError):
        raise ValueError("Ts must be a number.")

    if not np.isfinite(Ts) or Ts <= 0:
        raise ValueError("Ts must be greater than zero.")

    if len(x) == 0 or len(y) == 0:
        raise ValueError("Signals must not be empty.")

    lags, correlation = normalized_periodic_cross_correlation(x, y)

    best_correlation = float(np.max(correlation))

    ties = [
        i for i, value in enumerate(correlation)
        if value >= best_correlation - tie_tolerance
    ]

    length = len(lags)

    def signed_lag(index):
        if index > length // 2:
            return index - length
        return index

    best_index = min(
        ties,
        key=lambda i: (
            abs(signed_lag(i)),
            -signed_lag(i)
        )
    )

    best_lag = signed_lag(best_index)
    delay = best_lag * Ts

    return delay, best_lag, lags, correlation



class DSPTask5:

    def __init__(self, root):
        self.root = root
        self.root.title("DSP Task 5 - Correlation and Time Delay")
        self.root.geometry("1100x750")
        self.root.minsize(850, 600)

        self.signal1 = None
        self.signal2 = None
        self.signal1_indices = None
        self.signal2_indices = None

        self.create_widgets()

    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        files_frame = ttk.LabelFrame(
            main_frame,
            text="Load Signals",
            padding=10
        )
        files_frame.pack(fill=tk.X, pady=5)

        ttk.Button(
            files_frame,
            text="Load Signal 1",
            command=self.load_signal1
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            files_frame,
            text="Load Signal 2",
            command=self.load_signal2
        ).pack(side=tk.LEFT, padx=5)

        self.signal1_label = ttk.Label(
            files_frame,
            text="Signal 1: Not loaded"
        )
        self.signal1_label.pack(side=tk.LEFT, padx=15)

        self.signal2_label = ttk.Label(
            files_frame,
            text="Signal 2: Not loaded"
        )
        self.signal2_label.pack(side=tk.LEFT, padx=15)

        delay_frame = ttk.Frame(main_frame)
        delay_frame.pack(fill=tk.X, pady=8)

        ttk.Label(
            delay_frame,
            text="Sampling Time Ts:"
        ).pack(side=tk.LEFT, padx=5)

        self.ts_entry = ttk.Entry(delay_frame, width=12)
        self.ts_entry.insert(0, "1")
        self.ts_entry.pack(side=tk.LEFT, padx=5)

        operations_frame = ttk.LabelFrame(
            main_frame,
            text="Operations",
            padding=10
        )
        operations_frame.pack(fill=tk.X, pady=5)

        ttk.Button(
            operations_frame,
            text="Cross-Correlation",
            command=self.run_cross_correlation
        ).pack(side=tk.LEFT, padx=5, pady=5)

        ttk.Button(
            operations_frame,
            text="Auto-Correlation",
            command=self.run_auto_correlation
        ).pack(side=tk.LEFT, padx=5, pady=5)

        ttk.Button(
            operations_frame,
            text="Periodic Cross-Correlation",
            command=self.run_periodic_cross_correlation
        ).pack(side=tk.LEFT, padx=5, pady=5)

        ttk.Button(
            operations_frame,
            text="Time Delay",
            command=self.run_time_delay
        ).pack(side=tk.LEFT, padx=5, pady=5)

        ttk.Button(
            operations_frame,
            text="Test with Expected File",
            command=self.test_expected_file
        ).pack(side=tk.LEFT, padx=5, pady=5)

        ttk.Button(
            operations_frame,
            text="Clear Plots",
            command=self.clear_plots
        ).pack(side=tk.LEFT, padx=5, pady=5)

        self.result_label = ttk.Label(
            main_frame,
            text="Load signals to start.",
            font=("Arial", 11)
        )
        self.result_label.pack(fill=tk.X, pady=5)

        plot_frame = ttk.Frame(main_frame)
        plot_frame.pack(fill=tk.BOTH, expand=True)

        self.figure, self.axes = plt.subplots(
            2,
            1,
            figsize=(9, 6)
        )

        self.figure.tight_layout(pad=3)

        self.canvas = FigureCanvasTkAgg(
            self.figure,
            master=plot_frame
        )

        self.canvas.get_tk_widget().pack(
            fill=tk.BOTH,
            expand=True
        )

    def load_signal(self, signal_number):
        file_path = filedialog.askopenfilename(
            title=f"Select Signal {signal_number}",
            filetypes=[
                ("Text Files", "*.txt"),
                ("All Files", "*.*")
            ]
        )

        if not file_path:
            return

        try:
            indices, samples = read_signal(file_path)

            if len(samples) == 0:
                raise ValueError("The signal is empty.")

            if signal_number == 1:
                self.signal1_indices = indices
                self.signal1 = samples
                self.signal1_label.config(
                    text=f"Signal 1: {file_path.split('/')[-1]}"
                )
            else:
                self.signal2_indices = indices
                self.signal2 = samples
                self.signal2_label.config(
                    text=f"Signal 2: {file_path.split('/')[-1]}"
                )

            self.result_label.config(
                text=f"Signal {signal_number} loaded successfully."
            )

            self.plot_loaded_signals()

        except Exception as error:
            messagebox.showerror("File Error", str(error))

    def load_signal1(self):
        self.load_signal(1)

    def load_signal2(self):
        self.load_signal(2)

    def check_signal1(self):
        if self.signal1 is None:
            messagebox.showwarning(
                "Missing Signal",
                "Please load Signal 1 first."
            )
            return False

        return True

    def check_both_signals(self):
        if self.signal1 is None or self.signal2 is None:
            messagebox.showwarning(
                "Missing Signals",
                "Please load both signals first."
            )
            return False

        return True

    def plot_loaded_signals(self):
        self.axes[0].clear()
        self.axes[1].clear()

        if self.signal1 is not None:
            self.axes[0].stem(
                self.signal1_indices,
                self.signal1
            )
            self.axes[0].set_title("Signal 1")
            self.axes[0].set_xlabel("Index")
            self.axes[0].set_ylabel("Amplitude")
            self.axes[0].grid(True)

        if self.signal2 is not None:
            self.axes[1].stem(
                self.signal2_indices,
                self.signal2
            )
            self.axes[1].set_title("Signal 2")
            self.axes[1].set_xlabel("Index")
            self.axes[1].set_ylabel("Amplitude")
            self.axes[1].grid(True)

        self.figure.tight_layout()
        self.canvas.draw()

    def plot_result(self, lags, values, title):
        self.axes[0].clear()
        self.axes[1].clear()

        self.axes[0].stem(lags, values)
        self.axes[0].set_title(title)
        self.axes[0].set_xlabel("Lag")
        self.axes[0].set_ylabel("Correlation")
        self.axes[0].grid(True)

        self.axes[1].axis("off")

        self.figure.tight_layout()
        self.canvas.draw()

    def run_cross_correlation(self):
        if not self.check_both_signals():
            return

        try:
            lags, correlation = normalized_cross_correlation(
                self.signal1,
                self.signal2
            )

            self.plot_result(
                lags,
                correlation,
                "Normalized Cross-Correlation"
            )

            self.result_label.config(
                text="Cross-Correlation completed successfully."
            )

        except Exception as error:
            messagebox.showerror("Cross-Correlation Error", str(error))

    def run_auto_correlation(self):
        if not self.check_signal1():
            return

        try:
            lags, correlation = normalized_auto_correlation(
                self.signal1
            )

            self.plot_result(
                lags,
                correlation,
                "Normalized Auto-Correlation"
            )

            self.result_label.config(
                text="Auto-Correlation completed successfully."
            )

        except Exception as error:
            messagebox.showerror("Auto-Correlation Error", str(error))

    def run_periodic_cross_correlation(self):
        if not self.check_both_signals():
            return

        try:
            lags, correlation = normalized_periodic_cross_correlation(
                self.signal1,
                self.signal2
            )

            self.plot_result(
                lags,
                correlation,
                "Normalized Periodic Cross-Correlation"
            )

            self.result_label.config(
                text="Periodic Cross-Correlation completed successfully."
            )

        except Exception as error:
            messagebox.showerror(
                "Periodic Cross-Correlation Error",
                str(error)
            )

    def run_time_delay(self):
        if not self.check_both_signals():
            return

        try:
            Ts = self.ts_entry.get()

            delay, lag, lags, correlation = time_delay_analysis(
                self.signal1,
                self.signal2,
                Ts
            )

            self.plot_result(
                lags,
                correlation,
                "Periodic Cross-Correlation for Time Delay"
            )

            self.result_label.config(
                text=f"Time Delay = {delay} | Lag = {lag}"
            )

            messagebox.showinfo(
                "Time Delay",
                f"Time Delay = {delay}\nLag = {lag}"
            )

        except Exception as error:
            messagebox.showerror("Time Delay Error", str(error))

    def test_expected_file(self):
        if not self.check_both_signals():
            return

        file_path = filedialog.askopenfilename(
            title="Select Expected Output File",
            filetypes=[
                ("Text Files", "*.txt"),
                ("All Files", "*.*")
            ]
        )

        if not file_path:
            return

        try:
            expected_indices, expected_values = read_signal(file_path)

            actual_indices, actual_values = normalized_cross_correlation(
                self.signal1,
                self.signal2
            )

            indices_match = (
                len(actual_indices) == len(expected_indices)
                and np.allclose(
                    actual_indices,
                    expected_indices,
                    atol=1e-6,
                    rtol=0
                )
            )

            values_match = (
                len(actual_values) == len(expected_values)
                and np.allclose(
                    actual_values,
                    expected_values,
                    atol=1e-6,
                    rtol=0
                )
            )

            if indices_match and values_match:
                messagebox.showinfo(
                    "Test Result",
                    "Cross-Correlation: Passed"
                )
                self.result_label.config(
                    text="Cross-Correlation test passed."
                )
            else:
                messagebox.showerror(
                    "Test Result",
                    "Cross-Correlation: Failed"
                )
                self.result_label.config(
                    text="Cross-Correlation test failed."
                )

                print("Actual Indices:", actual_indices)
                print("Expected Indices:", expected_indices)
                print("Actual Values:", actual_values)
                print("Expected Values:", expected_values)

        except Exception as error:
            messagebox.showerror("Test Error", str(error))

    def clear_plots(self):
        self.axes[0].clear()
        self.axes[1].clear()

        self.axes[0].set_title("Plot 1")
        self.axes[1].set_title("Plot 2")

        self.result_label.config(text="Plots cleared.")

        self.figure.tight_layout()
        self.canvas.draw()


if __name__ == "__main__":
    root = tk.Tk()
    app = DSPTask5(root)
    root.mainloop()
