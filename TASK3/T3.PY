
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


BASE_DIR = Path(__file__).resolve().parent

OUTPUT_FILES = {
    "DFT": "DFT_Output.txt",
    "IDFT": "IDFT_Output.txt",
    "Remove DC Component": "Remove_DC_Output.txt",
}


def read_signal(file_path):
    data = np.loadtxt(file_path, skiprows=3)

    if data.ndim == 1:
        data = data.reshape(1, -1)

    if data.shape[1] < 2:
        raise ValueError("The signal file must contain two columns.")

    return data[:, 0], data[:, 1]


def write_time_signal(file_path, signal):
    signal = np.asarray(signal).real

    with open(file_path, "w", encoding="utf-8") as file:
        file.write("0\n0\n")
        file.write(f"{len(signal)}\n")

        for i, value in enumerate(signal):
            file.write(f"{i} {value:.10f}\n")


def write_frequency_signal(file_path, spectrum):
    with open(file_path, "w", encoding="utf-8") as file:
        file.write("1\n0\n")
        file.write(f"{len(spectrum)}\n")

        for value in spectrum:
            file.write(f"{abs(value):.10f} {np.angle(value):.10f}\n")


def perform_dft(signal):
    return np.fft.fft(np.asarray(signal, dtype=float))


def perform_idft(spectrum):
    result = np.fft.ifft(spectrum)

    if np.max(np.abs(result.imag)) > 1e-6:
        raise ValueError(
            "The spectrum does not produce a real signal."
        )

    return result.real


def remove_dc(signal):
    spectrum = perform_dft(signal)
    spectrum[0] = 0
    return perform_idft(spectrum)


class DSPApp:
    def __init__(self, root):
        self.root = root
        self.root.title("DSP Task 3")
        self.root.geometry("1250x950")
        self.root.minsize(1000, 750)

        self.operation = tk.StringVar(value="DFT")
        self.input_file = tk.StringVar(value="")

        self.amplitude_value = tk.DoubleVar(value=1.0)
        self.phase_value = tk.DoubleVar(value=0.0)
        self.frequency_bin = tk.StringVar(value="0")
        self.status = tk.StringVar(value="Select an operation and signal.")

        self.original_signal = None
        self.original_spectrum = None
        self.current_signal = None
        self.current_spectrum = None
        self.loaded_filename = None

        self.create_widgets()
        self.create_plot()

    def create_widgets(self):
        controls = ttk.LabelFrame(
            self.root,
            text="DSP Operations",
            padding=10
        )
        controls.pack(fill="x", padx=10, pady=8)

        ttk.Label(
            controls,
            text="Operation:"
        ).grid(row=0, column=0, padx=5, pady=5, sticky="w")

        operations = [
            "DFT",
            "Amplitude Spectrum",
            "Phase Spectrum",
            "Dominant Frequencies",
            "IDFT",
            "Remove DC Component",
        ]

        ttk.Combobox(
            controls,
            textvariable=self.operation,
            values=operations,
            state="readonly",
            width=25
        ).grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(
            controls,
            text="Input Signal:"
        ).grid(row=0, column=2, padx=5, pady=5, sticky="w")

        signal_options = sorted(
            file.name
            for file in BASE_DIR.glob("*.txt")
            if file.name not in OUTPUT_FILES.values()
        )

        if not signal_options:
            signal_options = ["No signal files found"]

        self.input_file.set(signal_options[0])

        ttk.OptionMenu(
            controls,
            self.input_file,
            signal_options[0],
            *signal_options
        ).grid(row=0, column=3, padx=5, pady=5)

        ttk.Button(
            controls,
            text="Run Operation",
            command=self.run_operation
        ).grid(row=1, column=1, padx=5, pady=5)

        ttk.Button(
            controls,
            text="Clear Plots",
            command=self.clear_plots
        ).grid(row=1, column=2, padx=5, pady=5)

        modify_frame = ttk.LabelFrame(
            self.root,
            text="Modified Signal Amplitude & Phase",
            padding=10
        )
        modify_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(
            modify_frame,
            text="Frequency Bin:"
        ).grid(row=0, column=0, padx=5, pady=5, sticky="w")

        ttk.Entry(
            modify_frame,
            textvariable=self.frequency_bin,
            width=10
        ).grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(
            modify_frame,
            text="Amplitude Index (-1 to 1):"
        ).grid(row=1, column=0, padx=5, pady=5, sticky="w")

        self.amplitude_scale = tk.Scale(
            modify_frame,
            variable=self.amplitude_value,
            from_=-1,
            to=1,
            resolution=0.01,
            orient="horizontal",
            length=450,
            command=self.update_slider_labels
        )
        self.amplitude_scale.grid(
            row=1,
            column=1,
            columnspan=2,
            padx=5,
            pady=5,
            sticky="ew"
        )

        self.amplitude_label = ttk.Label(
            modify_frame,
            text="1.00"
        )
        self.amplitude_label.grid(
            row=1, column=3, padx=5, pady=5
        )

        ttk.Label(
            modify_frame,
            text="Phase (-180° to 180°):"
        ).grid(row=2, column=0, padx=5, pady=5, sticky="w")

        self.phase_scale = tk.Scale(
            modify_frame,
            variable=self.phase_value,
            from_=-180,
            to=180,
            resolution=1,
            orient="horizontal",
            length=450,
            command=self.update_slider_labels
        )
        self.phase_scale.grid(
            row=2,
            column=1,
            columnspan=2,
            padx=5,
            pady=5,
            sticky="ew"
        )

        self.phase_label = ttk.Label(
            modify_frame,
            text="0°"
        )
        self.phase_label.grid(
            row=2, column=3, padx=5, pady=5
        )

        ttk.Button(
            modify_frame,
            text="Apply Modifications & Display DFT",
            command=self.apply_modifications
        ).grid(
            row=3,
            column=1,
            columnspan=2,
            padx=5,
            pady=8
        )

        ttk.Label(
            self.root,
            textvariable=self.status,
            relief="sunken",
            anchor="w"
        ).pack(fill="x", padx=10, pady=5)

    def create_plot(self):
        self.figure, self.axes = plt.subplots(
            3,
            1,
            figsize=(12, 10),
            dpi=100
        )

        self.figure.subplots_adjust(
            left=0.09,
            right=0.97,
            top=0.96,
            bottom=0.07,
            hspace=0.55
        )

        self.canvas = FigureCanvasTkAgg(
            self.figure,
            master=self.root
        )

        self.canvas.get_tk_widget().pack(
            fill="both",
            expand=True,
            padx=12,
            pady=8
        )

        self.canvas.draw()

    def update_slider_labels(self, _value=None):
        self.amplitude_label.config(
            text=f"{self.amplitude_value.get():.2f}"
        )
        self.phase_label.config(
            text=f"{self.phase_value.get():.0f}°"
        )

    def load_current_signal(self):
        filename = self.input_file.get()

        if filename == "No signal files found":
            raise FileNotFoundError(
                "Put your input signal .txt files in the T3.py folder."
            )

        file_path = BASE_DIR / filename

        if not file_path.is_file():
            raise FileNotFoundError(
                f"Signal file not found: {filename}"
            )

        _, signal = read_signal(file_path)

        self.original_signal = np.asarray(signal, dtype=float)
        self.original_spectrum = perform_dft(self.original_signal)
        self.current_signal = self.original_signal.copy()
        self.current_spectrum = self.original_spectrum.copy()
        self.loaded_filename = filename

    def ensure_current_signal(self):
        if (
            self.original_signal is None
            or self.loaded_filename != self.input_file.get()
        ):
            self.load_current_signal()

    def run_operation(self):
        try:
            self.load_current_signal()
            operation = self.operation.get()

            if operation == "DFT":
                output = BASE_DIR / OUTPUT_FILES["DFT"]
                write_frequency_signal(output, self.current_spectrum)

                self.plot_signal_and_spectrum(
                    self.current_signal,
                    self.current_spectrum
                )
                self.status.set(f"DFT saved to {output.name}")

            elif operation == "Amplitude Spectrum":
                self.plot_spectrum(
                    self.current_spectrum,
                    "magnitude"
                )
                self.status.set("Magnitude Spectrum displayed.")

            elif operation == "Phase Spectrum":
                self.plot_spectrum(
                    self.current_spectrum,
                    "phase"
                )
                self.status.set("Phase Spectrum displayed.")

            elif operation == "Dominant Frequencies":
                self.show_dominant_frequencies()

            elif operation == "IDFT":
                result = perform_idft(self.current_spectrum)
                output = BASE_DIR / OUTPUT_FILES["IDFT"]

                write_time_signal(output, result)
                self.plot_time_signal(result, "IDFT Signal")
                self.status.set(f"IDFT saved to {output.name}")

            elif operation == "Remove DC Component":
                result = remove_dc(self.original_signal)
                output = BASE_DIR / OUTPUT_FILES[
                    "Remove DC Component"
                ]

                write_time_signal(output, result)
                self.plot_time_signal(
                    result,
                    "Signal After Removing DC"
                )
                self.status.set(f"Result saved to {output.name}")

        except Exception as error:
            messagebox.showerror("Error", str(error))
            self.status.set("Operation failed.")

    def apply_modifications(self):
        try:
            self.ensure_current_signal()

            spectrum = self.original_spectrum
            n = len(spectrum)

            try:
                index = int(self.frequency_bin.get())
            except ValueError:
                raise ValueError(
                    "Frequency Bin must be an integer."
                )

            if not 0 <= index < n:
                raise ValueError(
                    f"Frequency Bin must be between 0 and {n - 1}."
                )

            amplitude_index = self.amplitude_value.get()
            phase_radians = np.deg2rad(self.phase_value.get())

            modified = spectrum.copy()

            original_magnitude = abs(spectrum[index])
            new_magnitude = (
                abs(amplitude_index) * original_magnitude
            )
            new_phase = phase_radians

            if amplitude_index < 0:
                new_phase += np.pi

            new_value = new_magnitude * np.exp(1j * new_phase)
            mirror_index = (-index) % n

            if mirror_index == index:
                modified[index] = new_value.real
            else:
                modified[index] = new_value
                modified[mirror_index] = np.conjugate(new_value)

            result = perform_idft(modified)

            self.current_spectrum = modified
            self.current_signal = result

            write_frequency_signal(
                BASE_DIR / OUTPUT_FILES["DFT"],
                modified
            )
            write_time_signal(
                BASE_DIR / OUTPUT_FILES["IDFT"],
                result
            )

            self.plot_signal_and_spectrum(
                result,
                modified
            )

            self.status.set(
                f"Modified bin {index}. DFT and IDFT results saved."
            )

        except Exception as error:
            messagebox.showerror(
                "Modification Error",
                str(error)
            )
            self.status.set("Could not apply modifications.")

    def set_time_scale(self, axis):
        axis.set_ylim(-3.5, 3.5)
        axis.set_yticks(np.arange(-3.5, 3.51, 0.5))

    def plot_signal_and_spectrum(self, signal, spectrum):
        self.clear_plots()

        self.axes[0].stem(
            np.arange(len(signal)),
            signal,
            basefmt=" "
        )
        self.axes[0].set_title("Time Domain Signal", fontsize=12)
        self.axes[0].set_xlabel("Sample")
        self.axes[0].set_ylabel("Amplitude")
        self.set_time_scale(self.axes[0])
        self.axes[0].grid(True)

        self.axes[1].stem(
            np.arange(len(spectrum)),
            np.abs(spectrum),
            basefmt=" "
        )
        self.axes[1].set_title("Magnitude Spectrum", fontsize=12)
        self.axes[1].set_xlabel("Frequency Bin")
        self.axes[1].set_ylabel("Magnitude")
        self.axes[1].grid(True)

        self.axes[2].stem(
            np.arange(len(spectrum)),
            np.angle(spectrum),
            basefmt=" "
        )
        self.axes[2].set_title("Phase Spectrum", fontsize=12)
        self.axes[2].set_xlabel("Frequency Bin")
        self.axes[2].set_ylabel("Phase (radians)")
        self.axes[2].grid(True)

        self.figure.subplots_adjust(
            left=0.09,
            right=0.97,
            top=0.96,
            bottom=0.07,
            hspace=0.55
        )
        self.canvas.draw()

    def plot_time_signal(self, signal, title):
        self.clear_plots()

        self.axes[0].stem(
            np.arange(len(signal)),
            signal,
            basefmt=" "
        )
        self.axes[0].set_title(title, fontsize=12)
        self.axes[0].set_xlabel("Sample")
        self.axes[0].set_ylabel("Amplitude")
        self.set_time_scale(self.axes[0])
        self.axes[0].grid(True)

        self.figure.subplots_adjust(
            left=0.09,
            right=0.97,
            top=0.96,
            bottom=0.07,
            hspace=0.55
        )
        self.canvas.draw()

    def plot_spectrum(self, spectrum, kind):
        self.clear_plots()
        bins = np.arange(len(spectrum))

        if kind == "magnitude":
            values = np.abs(spectrum)
            title = "Magnitude Spectrum"
            ylabel = "Magnitude"
            axis = self.axes[1]
        else:
            values = np.angle(spectrum)
            title = "Phase Spectrum"
            ylabel = "Phase (radians)"
            axis = self.axes[2]

        axis.stem(bins, values, basefmt=" ")
        axis.set_title(title, fontsize=12)
        axis.set_xlabel("Frequency Bin")
        axis.set_ylabel(ylabel)
        axis.grid(True)

        self.figure.subplots_adjust(
            left=0.09,
            right=0.97,
            top=0.96,
            bottom=0.07,
            hspace=0.55
        )
        self.canvas.draw()

    def show_dominant_frequencies(self):
        magnitudes = np.abs(self.current_spectrum)
        n = len(magnitudes)

        indices = np.argsort(magnitudes)[::-1][:min(5, n)]

        result = "\n".join(
            f"Bin {i}: Magnitude = {magnitudes[i]:.6f}"
            for i in indices
        )

        messagebox.showinfo("Dominant Frequencies", result)
        self.status.set("Dominant frequencies displayed.")

    def clear_plots(self):
        for axis in getattr(self, "axes", []):
            axis.clear()
            axis.grid(True)

        if hasattr(self, "canvas"):
            self.figure.subplots_adjust(
                left=0.09,
                right=0.97,
                top=0.96,
                bottom=0.07,
                hspace=0.55
            )
            self.canvas.draw()


if __name__ == "__main__":
    root = tk.Tk()
    app = DSPApp(root)
    root.mainloop()
