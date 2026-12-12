
import tkinter as tk
from tkinter import ttk, messagebox
import math
import os
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def read_signal(file_name):
    values = []

    with open(file_name, "r") as file:
        lines = file.readlines()

    for line in lines[3:]:
        parts = line.strip().split()

        if len(parts) >= 2:
            values.append(float(parts[1]))
        elif len(parts) == 1 and parts[0]:
            values.append(float(parts[0]))

    return values


def subtraction(signal1, signal2):
    if len(signal1) != len(signal2):
        raise ValueError("Signals must have the same length.")

    return [a - b for a, b in zip(signal1, signal2)]


def squaring(signal):
    return [x ** 2 for x in signal]


def normalization(signal, minimum=0, maximum=1):
    if not signal:
        return []

    signal_min = min(signal)
    signal_max = max(signal)

    if signal_max == signal_min:
        return [minimum for _ in signal]

    return [
        minimum + ((x - signal_min) / (signal_max - signal_min))
        * (maximum - minimum)
        for x in signal
    ]


def accumulation(signal):
    result = []
    total = 0

    for value in signal:
        total += value
        result.append(total)

    return result


def quantize(signal, levels):
    if not signal:
        return [], [], [], []

    signal_min = min(signal)
    signal_max = max(signal)
    delta = (signal_max - signal_min) / levels
    bits = math.ceil(math.log2(levels))

    interval_indices = []
    encoded_values = []
    quantized_values = []
    sampled_error = []

    for value in signal:
        if delta == 0:
            index = 0
        else:
            index = math.floor((value - signal_min) / delta)
            index = max(0, min(index, levels - 1))

        quantized = signal_min + (index + 0.5) * delta
        encoded = format(index, f"0{bits}b")
        error = quantized - value

        interval_indices.append(index + 1)
        encoded_values.append(encoded)
        quantized_values.append(quantized)
        sampled_error.append(error)

    return (
        interval_indices,
        encoded_values,
        quantized_values,
        sampled_error
    )


def quantization_test1_data(file_name):
    return read_signal(file_name)


def quantization_test2_data(file_name):
    return read_signal(file_name)


class Task2GUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Signal Processing - Task 2")
        self.root.geometry("900x780")
        self.root.resizable(False, False)

        title = tk.Label(
            root,
            text="Signal Processing - Task 2",
            font=("Arial", 20, "bold")
        )
        title.pack(pady=15)

        signals_frame = tk.LabelFrame(
            root,
            text="Signal Operations",
            font=("Arial", 12, "bold"),
            padx=15,
            pady=12
        )
        signals_frame.pack(fill="x", padx=30, pady=8)

        self.create_signal_section(signals_frame, 1, "Signal 1")
        self.create_signal_section(signals_frame, 2, "Signal 2")
        self.create_signal_section(signals_frame, 3, "Signal 3")

        subtraction_frame = tk.LabelFrame(
            root,
            text="Subtraction",
            font=("Arial", 12, "bold"),
            padx=15,
            pady=10
        )
        subtraction_frame.pack(fill="x", padx=30, pady=8)

        tk.Label(
            subtraction_frame,
            text="Signal 1"
        ).grid(row=0, column=0, padx=8, pady=8)

        self.sub_signal1 = ttk.Combobox(
            subtraction_frame,
            values=["Signal 1", "Signal 2", "Signal 3"],
            state="readonly",
            width=15
        )
        self.sub_signal1.current(0)
        self.sub_signal1.grid(row=0, column=1, padx=8)

        tk.Label(
            subtraction_frame,
            text="−"
        ).grid(row=0, column=2, padx=5)

        tk.Label(
            subtraction_frame,
            text="Signal 2"
        ).grid(row=0, column=3, padx=8)

        self.sub_signal2 = ttk.Combobox(
            subtraction_frame,
            values=["Signal 1", "Signal 2", "Signal 3"],
            state="readonly",
            width=15
        )
        self.sub_signal2.current(1)
        self.sub_signal2.grid(row=0, column=4, padx=8)

        tk.Button(
            subtraction_frame,
            text="Subtract",
            width=15,
            command=self.run_subtraction
        ).grid(row=0, column=5, padx=15)

        quant_frame = tk.LabelFrame(
            root,
            text="Quantization",
            font=("Arial", 12, "bold"),
            padx=15,
            pady=12
        )
        quant_frame.pack(fill="x", padx=30, pady=8)

        tk.Button(
            quant_frame,
            text="Test Case 1\n3 Bits",
            width=20,
            height=3,
            command=self.run_test1
        ).grid(row=0, column=0, padx=30, pady=5)

        tk.Button(
            quant_frame,
            text="Test Case 2\n4 Levels",
            width=20,
            height=3,
            command=self.run_test2
        ).grid(row=0, column=1, padx=30, pady=5)

        self.status = tk.Label(
            root,
            text="Ready",
            font=("Arial", 11)
        )
        self.status.pack(pady=8)

    def create_signal_section(self, parent, number, name):
        frame = tk.LabelFrame(
            parent,
            text=name,
            font=("Arial", 11, "bold"),
            padx=10,
            pady=8
        )
        frame.pack(fill="x", padx=5, pady=4)

        tk.Button(
            frame,
            text="Squaring",
            width=18,
            command=lambda n=number: self.run_squaring(n)
        ).grid(row=0, column=0, padx=8, pady=5)

        tk.Button(
            frame,
            text="Normalization 0 to 1",
            width=20,
            command=lambda n=number: self.run_normalization(n, 0, 1)
        ).grid(row=0, column=1, padx=8, pady=5)

        tk.Button(
            frame,
            text="Normalization -1 to 1",
            width=20,
            command=lambda n=number: self.run_normalization(n, -1, 1)
        ).grid(row=0, column=2, padx=8, pady=5)

        tk.Button(
            frame,
            text="Accumulation",
            width=18,
            command=lambda n=number: self.run_accumulation(n)
        ).grid(row=0, column=3, padx=8, pady=5)

    def get_signal(self, number):
        file_name = os.path.join(BASE_DIR, f"Signal{number}.txt")

        if not os.path.exists(file_name):
            raise FileNotFoundError(
                f"Signal{number}.txt was not found in the TASK2 folder."
            )

        return read_signal(file_name)

    def show_graph(self, title, values, original=None):
        if not values:
            messagebox.showwarning(
                "Warning",
                "No signal data to display."
            )
            return

        window = tk.Toplevel(self.root)
        window.title(title)
        window.geometry("950x600")

        fig, ax = plt.subplots(figsize=(10, 5))

        if original is not None:
            if len(original) != len(values):
                plt.close(fig)
                window.destroy()
                messagebox.showerror(
                    "Error",
                    "Original and processed signals must have the same length."
                )
                return

            samples = range(len(original))

            ax.plot(
                samples,
                original,
                label="Original Signal",
                marker="o",
                markersize=3,
                linewidth=1
            )

            ax.step(
                samples,
                values,
                where="mid",
                label="Quantized Signal",
                linewidth=2
            )

            ax.legend()
        else:
            ax.plot(
                range(len(values)),
                values,
                marker="o",
                markersize=3,
                linewidth=1
            )

        ax.set_title(title)
        ax.set_xlabel("Sample Index")
        ax.set_ylabel("Amplitude")
        ax.grid(True)

        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=window)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        plt.close(fig)

    def run_squaring(self, number):
        try:
            signal = self.get_signal(number)
            result = squaring(signal)

            self.show_graph(
                f"Signal {number} - Squaring",
                result
            )
            self.status.config(text="Squaring completed")

        except Exception as error:
            messagebox.showerror("Error", str(error))

    def run_normalization(self, number, minimum, maximum):
        try:
            signal = self.get_signal(number)
            result = normalization(signal, minimum, maximum)

            self.show_graph(
                f"Signal {number} - Normalization {minimum} to {maximum}",
                result
            )
            self.status.config(text="Normalization completed")

        except Exception as error:
            messagebox.showerror("Error", str(error))

    def run_accumulation(self, number):
        try:
            signal = self.get_signal(number)
            result = accumulation(signal)

            self.show_graph(
                f"Signal {number} - Accumulation",
                result
            )
            self.status.config(text="Accumulation completed")

        except Exception as error:
            messagebox.showerror("Error", str(error))

    def run_subtraction(self):
        try:
            number1 = int(self.sub_signal1.get()[-1])
            number2 = int(self.sub_signal2.get()[-1])

            signal1 = self.get_signal(number1)
            signal2 = self.get_signal(number2)
            result = subtraction(signal1, signal2)

            self.show_graph(
                f"Signal {number1} - Signal {number2}",
                result
            )
            self.status.config(text="Subtraction completed")

        except Exception as error:
            messagebox.showerror("Error", str(error))

    def run_test1(self):
        try:
            file_name = os.path.join(BASE_DIR, "Quan1_input.txt")

            if not os.path.exists(file_name):
                raise FileNotFoundError(
                    "Quan1_input.txt was not found."
                )

            signal = quantization_test1_data(file_name)
            _, _, quantized, _ = quantize(signal, 8)

            self.show_graph(
                "Quantization Test Case 1 - 3 Bits",
                quantized,
                original=signal
            )

            self.status.config(
                text="Quantization Test Case 1 completed"
            )

        except Exception as error:
            messagebox.showerror("Error", str(error))

    def run_test2(self):
        try:
            file_name = os.path.join(BASE_DIR, "Quan2_input.txt")

            if not os.path.exists(file_name):
                raise FileNotFoundError(
                    "Quan2_input.txt was not found."
                )

            signal = quantization_test2_data(file_name)
            _, _, quantized, _ = quantize(signal, 4)

            self.show_graph(
                "Quantization Test Case 2 - 4 Levels",
                quantized,
                original=signal
            )

            self.status.config(
                text="Quantization Test Case 2 completed"
            )

        except Exception as error:
            messagebox.showerror("Error", str(error))


if __name__ == "__main__":
    root = tk.Tk()
    app = Task2GUI(root)
    root.mainloop()