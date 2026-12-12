
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


def read_signal(filename):
    indices = []
    samples = []

    with open(filename, "r") as file:
        for line in file:
            parts = line.replace(",", " ").split()

            if len(parts) < 2:
                continue

            try:
                n = float(parts[0])
                x = float(parts[1])

                indices.append(n)
                samples.append(x)

            except ValueError:
                continue

    if not samples:
        raise ValueError("Invalid signal file!")

    return np.array(indices), np.array(samples)


def moving_average(indices, samples, window_size):
    indices = np.asarray(indices)
    samples = np.asarray(samples, dtype=float)

    if window_size <= 0:
        raise ValueError("Window size must be greater than zero")

    if window_size > len(samples):
        raise ValueError("Window size cannot exceed signal length")

    count = len(samples) - window_size + 1

    result = np.array([
        samples[i:i + window_size].mean()
        for i in range(count)
    ])

    return indices[:count], result


def first_derivative(indices, x):
    indices = np.asarray(indices)
    x = np.asarray(x, dtype=float)

    return indices[1:], x[1:] - x[:-1]


def second_derivative(indices, x):
    indices = np.asarray(indices)
    x = np.asarray(x, dtype=float)

    return indices[1:-1], x[2:] - 2 * x[1:-1] + x[:-2]


def shift_signal(indices, x, k):
    return np.asarray(indices) + k, np.array(x, dtype=float)


def folding(indices, x):
    indices = np.asarray(indices)
    x = np.asarray(x, dtype=float)

    result_indices = -indices
    order = np.argsort(result_indices)

    return result_indices[order], x[order]


def remove_dc(indices, x):
    x = np.asarray(x, dtype=float)

    return np.asarray(indices), x - x.mean()


def convolution(indices1, x1, indices2, x2):
    indices1 = np.asarray(indices1)
    indices2 = np.asarray(indices2)
    x1 = np.asarray(x1, dtype=float)
    x2 = np.asarray(x2, dtype=float)

    n1 = len(x1)
    n2 = len(x2)

    result = np.zeros(n1 + n2 - 1)

    for i in range(n1):
        for j in range(n2):
            result[i + j] += x1[i] * x2[j]

    start = indices1.min() + indices2.min()
    result_indices = start + np.arange(n1 + n2 - 1)

    return result_indices, result


class DSPTask4:

    def __init__(self, root):
        self.root = root
        self.root.title("DSP Task 4")
        self.root.geometry("1200x750")
        self.root.minsize(950, 650)

        self.loaded_signals = []
        self.indices = None
        self.signal = None
        self.result = None
        self.result_indices = None
        self.signal_name = ""

        self.create_interface()

    def create_menu(self):
        menubar = tk.Menu(self.root)

        time_domain = tk.Menu(menubar, tearoff=0)

        time_domain.add_command(
            label="Smoothing (Moving Average)",
            command=lambda: self.run_from_menu("Moving Average")
        )

        sharpening = tk.Menu(time_domain, tearoff=0)

        sharpening.add_command(
            label="First Derivative",
            command=lambda: self.run_from_menu("First Derivative")
        )

        sharpening.add_command(
            label="Second Derivative",
            command=lambda: self.run_from_menu("Second Derivative")
        )

        time_domain.add_cascade(
            label="Sharpening",
            menu=sharpening
        )

        time_domain.add_command(
            label="Delay / Advance Signal",
            command=lambda: self.run_from_menu("Delay / Advance")
        )

        time_domain.add_command(
            label="Fold Signal",
            command=lambda: self.run_from_menu("Folding")
        )

        time_domain.add_command(
            label="Delay / Advance Folded Signal",
            command=lambda: self.run_from_menu("Shift Folded Signal")
        )

        time_domain.add_command(
            label="Remove DC Component",
            command=lambda: self.run_from_menu("Remove DC Component")
        )

        time_domain.add_command(
            label="Convolution",
            command=lambda: self.run_from_menu("Convolution")
        )

        menubar.add_cascade(
            label="Time Domain",
            menu=time_domain
        )

        self.root.config(menu=menubar)

    def run_from_menu(self, operation_name):
        self.operation.set(operation_name)
        self.run_operation()

    def create_interface(self):
        self.create_menu()

        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)

        title = ttk.Label(
            main,
            text="DSP Task 4",
            font=("Arial", 20, "bold")
        )
        title.pack(pady=10)

        controls = ttk.Frame(main)
        controls.pack(fill="x", pady=10)

        ttk.Label(
            controls,
            text="Operation:",
            font=("Arial", 11, "bold")
        ).pack(side="left", padx=5)

        self.operation = ttk.Combobox(
            controls,
            values=[
                "Moving Average",
                "First Derivative",
                "Second Derivative",
                "Delay / Advance",
                "Folding",
                "Shift Folded Signal",
                "Remove DC Component",
                "Convolution"
            ],
            state="readonly",
            width=25
        )

        self.operation.current(0)
        self.operation.pack(side="left", padx=8)

        ttk.Button(
            controls,
            text="Load Signal(s)",
            command=self.load_signal
        ).pack(side="left", padx=5)

        ttk.Button(
            controls,
            text="Run Operation",
            command=self.run_operation
        ).pack(side="left", padx=5)

        ttk.Button(
            controls,
            text="Clear Plots",
            command=self.clear_plots
        ).pack(side="left", padx=5)

        ttk.Button(
            controls,
            text="Clear Signals",
            command=self.clear_signals
        ).pack(side="left", padx=5)

        self.file_label = ttk.Label(
            main,
            text="No signals selected",
            font=("Arial", 10)
        )
        self.file_label.pack(pady=5)

        self.figure, self.axes = plt.subplots(
            2, 1,
            figsize=(11, 7)
        )

        self.figure.tight_layout(pad=3)

        self.canvas = FigureCanvasTkAgg(
            self.figure,
            master=main
        )

        self.canvas.get_tk_widget().pack(
            fill="both",
            expand=True
        )

    def load_signal(self):
        filenames = filedialog.askopenfilenames(
            title="Select Signals",
            filetypes=[("Text Files", "*.txt")]
        )

        if not filenames:
            return

        try:
            for filename in filenames:
                indices, samples = read_signal(filename)

                self.loaded_signals.append({
                    "name": Path(filename).name,
                    "indices": indices,
                    "samples": samples
                })

            last_signal = self.loaded_signals[-1]

            self.indices = last_signal["indices"]
            self.signal = last_signal["samples"]
            self.signal_name = last_signal["name"]

            self.result = None
            self.result_indices = None

            self.file_label.config(
                text=f"Loaded {len(self.loaded_signals)} signal(s)"
            )

            self.plot_original()

        except Exception as error:
            messagebox.showerror("Error", str(error))

    def plot_original(self):
        self.axes[0].clear()
        self.axes[1].clear()

        for i, signal in enumerate(self.loaded_signals):
            color = f"C{i % 10}"

            self.axes[0].stem(
                signal["indices"],
                signal["samples"],
                linefmt=color + "-",
                markerfmt=color + "o",
                basefmt="k-",
                label=signal["name"]
            )

        self.axes[0].set_title("Original Signals")
        self.axes[0].set_xlabel("n")
        self.axes[0].set_ylabel("Amplitude")
        self.axes[0].grid(True)

        if self.loaded_signals:
            self.axes[0].legend()

        self.axes[1].set_title("Result Signal")
        self.axes[1].set_xlabel("n")
        self.axes[1].set_ylabel("Amplitude")
        self.axes[1].grid(True)

        self.figure.tight_layout()
        self.canvas.draw()

    def run_operation(self):
        if not self.loaded_signals:
            messagebox.showwarning(
                "Warning",
                "Please load at least one signal first!"
            )
            return

        last_signal = self.loaded_signals[-1]

        self.indices = last_signal["indices"]
        self.signal = last_signal["samples"]
        self.signal_name = last_signal["name"]

        operation = self.operation.get()

        x = self.signal.copy()
        indices = self.indices.copy()

        try:
            if operation == "Moving Average":
                window = simpledialog.askinteger(
                    "Moving Average",
                    "Enter number of points:",
                    minvalue=1
                )

                if window is None:
                    return

                self.result_indices, self.result = moving_average(
                    indices, x, window
                )

            elif operation == "First Derivative":
                if len(x) < 2:
                    raise ValueError("Signal needs at least 2 samples!")

                self.result_indices, self.result = first_derivative(
                    indices, x
                )

            elif operation == "Second Derivative":
                if len(x) < 3:
                    raise ValueError("Signal needs at least 3 samples!")

                self.result_indices, self.result = second_derivative(
                    indices, x
                )

            elif operation == "Delay / Advance":
                k = simpledialog.askinteger(
                    "Delay / Advance",
                    "Enter shift value k:\nPositive = Delay\nNegative = Advance"
                )

                if k is None:
                    return

                self.result_indices, self.result = shift_signal(
                    indices, x, k
                )

            elif operation == "Folding":
                self.result_indices, self.result = folding(
                    indices, x
                )

            elif operation == "Shift Folded Signal":
                folded_indices, folded_signal = folding(indices, x)

                k = simpledialog.askinteger(
                    "Shift Folded Signal",
                    "Enter shift value k:\nPositive = Delay\nNegative = Advance"
                )

                if k is None:
                    return

                self.result_indices, self.result = shift_signal(
                    folded_indices,
                    folded_signal,
                    k
                )

            elif operation == "Remove DC Component":
                self.result_indices, self.result = remove_dc(
                    indices, x
                )

            elif operation == "Convolution":
                if len(self.loaded_signals) < 2:
                    raise ValueError(
                        "Load at least two signals for convolution!"
                    )

                first_signal = self.loaded_signals[0]

                result_indices = first_signal["indices"].copy()
                result_samples = first_signal["samples"].copy()

                signal_names = [first_signal["name"]]

                for signal in self.loaded_signals[1:]:
                    result_indices, result_samples = convolution(
                        result_indices,
                        result_samples,
                        signal["indices"],
                        signal["samples"]
                    )

                    signal_names.append(signal["name"])

                self.result_indices = result_indices
                self.result = result_samples

                self.file_label.config(
                    text="Convolution: " + " * ".join(signal_names)
                )

            else:
                raise ValueError("Please select an operation!")

            self.plot_result(operation)

        except Exception as error:
            messagebox.showerror(
                "Operation Error",
                str(error)
            )

    def plot_result(self, operation):
        self.axes[0].clear()
        self.axes[1].clear()

        for i, signal in enumerate(self.loaded_signals):
            color = f"C{i % 10}"

            self.axes[0].stem(
                signal["indices"],
                signal["samples"],
                linefmt=color + "-",
                markerfmt=color + "o",
                basefmt="k-",
                label=signal["name"]
            )

        self.axes[0].set_title("Original Signals")
        self.axes[0].set_xlabel("n")
        self.axes[0].set_ylabel("Amplitude")
        self.axes[0].grid(True)

        if self.loaded_signals:
            self.axes[0].legend()

        self.axes[1].stem(
            self.result_indices,
            self.result,
            linefmt="r-",
            markerfmt="ro",
            basefmt="k-",
            label="Result"
        )

        self.axes[1].set_title(operation)
        self.axes[1].set_xlabel("n")
        self.axes[1].set_ylabel("Amplitude")
        self.axes[1].grid(True)
        self.axes[1].legend()

        self.figure.tight_layout()
        self.canvas.draw()

    def clear_plots(self):
        self.axes[0].clear()
        self.axes[1].clear()

        self.axes[0].set_title("Original Signals")
        self.axes[1].set_title("Result Signal")

        self.axes[0].grid(True)
        self.axes[1].grid(True)

        self.canvas.draw()

    def clear_signals(self):
        self.loaded_signals.clear()

        self.indices = None
        self.signal = None
        self.result = None
        self.result_indices = None
        self.signal_name = ""

        self.file_label.config(text="No signals selected")

        self.clear_plots()


if __name__ == "__main__":
    root = tk.Tk()
    app = DSPTask4(root)
    root.mainloop()
