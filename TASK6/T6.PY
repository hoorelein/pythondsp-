import math
from pathlib import Path
import numpy as np

WINDOWS = {
    "rectangular": {"attenuation": 21, "constant": 0.9},
    "hann": {"attenuation": 44, "constant": 3.1},
    "hamming": {"attenuation": 53, "constant": 3.3},
    "blackman": {"attenuation": 74, "constant": 5.5},
}


def read_signal(file_path):
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Input file not found: {path}")
    indices = []
    samples = []
    with path.open("r", encoding="utf-8") as file:
        for line in file:
            parts = line.strip().replace(",", " ").split()
            if len(parts) < 2:
                continue
            try:
                indices.append(int(float(parts[0])))
                samples.append(float(parts[1]))
            except ValueError:
                continue
    if not samples:
        raise ValueError("No valid index/sample pairs found in the input file.")
    return np.asarray(indices, dtype=int), np.asarray(samples, dtype=float)


def save_signal(file_path, indices, samples):
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        file.write("0\n0\n")
        file.write(f"{len(samples)}\n")
        for index, sample in zip(indices, samples):
            file.write(f"{int(index)} {float(sample):.10f}\n")


def save_coefficients(file_path, indices, coefficients):
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        file.write("0\n0\n")
        file.write(f"{len(coefficients)}\n")
        for index, coef in zip(indices, coefficients):
            file.write(f"{int(index)} {float(coef):.10f}\n")


def choose_window(stop_attenuation):
    if stop_attenuation <= 21:
        return "rectangular"
    if stop_attenuation <= 44:
        return "hann"
    if stop_attenuation <= 53:
        return "hamming"
    return "blackman"


def odd_tap_count(order):
    taps = max(3, int(math.ceil(order)))
    if taps % 2 == 0:
        taps += 1
    return taps


def window_values(window_name, tap_count):
    if window_name == "rectangular":
        return np.ones(tap_count)
    if window_name == "hann":
        return np.hanning(tap_count)
    if window_name == "hamming":
        return np.hamming(tap_count)
    if window_name == "blackman":
        return np.blackman(tap_count)
    raise ValueError("Unknown window type.")


def ideal_low_pass(normalized_cutoff, n):
    return 2.0 * normalized_cutoff * np.sinc(2.0 * normalized_cutoff * n)


def design_fir(filter_type, fs, stop_attenuation, transition_band, fc=None, f1=None, f2=None):
    if fs <= 0 or transition_band <= 0 or stop_attenuation <= 0:
        raise ValueError("Fs, transition band and stop-band attenuation must be positive.")
    window_name = choose_window(stop_attenuation)
    order_constant = WINDOWS[window_name]["constant"]
    normalized_transition = transition_band / fs
    tap_count = odd_tap_count(order_constant / normalized_transition)
    half_transition = transition_band / 2.0
    center = (tap_count - 1) // 2
    n = np.arange(-center, center + 1, dtype=float)
    kind = " ".join(filter_type.lower().replace("_", " ").replace("-", " ").split())
    if kind in ("low", "low pass", "lowpass"):
        if fc is None:
            raise ValueError("Fc is required for Low Pass filter.")
        adjusted = fc + half_transition
        if not (0 < adjusted < fs / 2):
            raise ValueError("Adjusted cutoff frequency must be between 0 and Fs/2.")
        hd = ideal_low_pass(adjusted / fs, n)
    elif kind in ("high", "high pass", "highpass"):
        if fc is None:
            raise ValueError("Fc is required for High Pass filter.")
        adjusted = fc - half_transition
        if not (0 < adjusted < fs / 2):
            raise ValueError("Adjusted cutoff frequency must be between 0 and Fs/2.")
        hd = -ideal_low_pass(adjusted / fs, n)
        hd[center] += 1.0
    elif kind in ("band pass", "bandpass"):
        if f1 is None or f2 is None or f1 >= f2:
            raise ValueError("Band Pass requires F1 < F2.")
        adj1 = f1 - half_transition
        adj2 = f2 + half_transition
        if not (0 < adj1 < adj2 < fs / 2):
            raise ValueError("Adjusted band edges must be between 0 and Fs/2.")
        hd = ideal_low_pass(adj2 / fs, n) - ideal_low_pass(adj1 / fs, n)
    elif kind in ("band stop", "bandstop"):
        if f1 is None or f2 is None or f1 >= f2:
            raise ValueError("Band Stop requires F1 < F2.")
        adj1 = f1 + half_transition
        adj2 = f2 - half_transition
        if not (0 < adj1 < adj2 < fs / 2):
            raise ValueError("Adjusted band edges must be between 0 and Fs/2.")
        hd = -(ideal_low_pass(adj2 / fs, n) - ideal_low_pass(adj1 / fs, n))
        hd[center] += 1.0
    else:
        raise ValueError("Filter type must be Low Pass, High Pass, Band Pass or Band Stop.")
    coefficients = hd * window_values(window_name, tap_count)
    coefficients = (coefficients + coefficients[::-1]) / 2.0
    return n.astype(int), coefficients, window_name


def filter_signal(input_indices, input_samples, coefficients, coefficient_indices):
    output_samples = np.convolve(input_samples, coefficients)
    first_index = int(input_indices[0] + coefficient_indices[0])
    output_indices = np.arange(first_index, first_index + len(output_samples))
    return output_indices, output_samples


class FIRFilterApp:
    def __init__(self, root):
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
        import matplotlib
        matplotlib.use("TkAgg")
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        from matplotlib.figure import Figure
        self.tk = tk
        self.ttk = ttk
        self.filedialog = filedialog
        self.messagebox = messagebox
        self.FigureCanvasTkAgg = FigureCanvasTkAgg
        self.Figure = Figure
        self.root = root
        self.root.title("FIR Filter Design - Window Method")
        self.root.geometry("1100x850")
        self.root.minsize(900, 700)
        self.input_indices = None
        self.input_samples = None
        self.coef_indices = None
        self.coefficients = None
        self.output_indices = None
        self.output_samples = None
        self._build_ui()

    def _build_ui(self):
        tk = self.tk
        ttk = self.ttk
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)
        left = ttk.Frame(main)
        left.pack(side="left", fill="y", padx=(0, 10))
        right = ttk.Frame(main)
        right.pack(side="right", fill="both", expand=True)
        title = ttk.Label(left, text="FIR Filter Designer", font=("Segoe UI", 16, "bold"))
        title.pack(pady=(0, 12))
        sig_frame = ttk.LabelFrame(left, text="Input Signal", padding=8)
        sig_frame.pack(fill="x", pady=4)
        self.input_path_var = tk.StringVar()
        ttk.Entry(sig_frame, textvariable=self.input_path_var, width=32).pack(side="left", fill="x", expand=True)
        ttk.Button(sig_frame, text="Browse", command=self._browse_signal).pack(side="left", padx=(6, 0))
        cfg_frame = ttk.LabelFrame(left, text="Filter Configuration", padding=8)
        cfg_frame.pack(fill="x", pady=4)
        ttk.Label(cfg_frame, text="Filter Type:").grid(row=0, column=0, sticky="w", pady=3)
        self.filter_type_var = tk.StringVar(value="Low Pass")
        self.filter_combo = ttk.Combobox(
            cfg_frame,
            textvariable=self.filter_type_var,
            values=["Low Pass", "High Pass", "Band Pass", "Band Stop"],
            state="readonly",
            width=18,
        )
        self.filter_combo.grid(row=0, column=1, sticky="ew", pady=3)
        self.filter_combo.bind("<<ComboboxSelected>>", self._update_fields)
        ttk.Label(cfg_frame, text="Fs (Hz):").grid(row=1, column=0, sticky="w", pady=3)
        self.fs_var = tk.StringVar(value="8000")
        ttk.Entry(cfg_frame, textvariable=self.fs_var, width=20).grid(row=1, column=1, sticky="ew", pady=3)
        ttk.Label(cfg_frame, text="Stop Attenuation (dB):").grid(row=2, column=0, sticky="w", pady=3)
        self.att_var = tk.StringVar(value="50")
        ttk.Entry(cfg_frame, textvariable=self.att_var, width=20).grid(row=2, column=1, sticky="ew", pady=3)
        ttk.Label(cfg_frame, text="Transition Band (Hz):").grid(row=3, column=0, sticky="w", pady=3)
        self.trans_var = tk.StringVar(value="500")
        ttk.Entry(cfg_frame, textvariable=self.trans_var, width=20).grid(row=3, column=1, sticky="ew", pady=3)
        ttk.Label(cfg_frame, text="Fc (Hz):").grid(row=4, column=0, sticky="w", pady=3)
        self.fc_var = tk.StringVar(value="1500")
        self.fc_entry = ttk.Entry(cfg_frame, textvariable=self.fc_var, width=20)
        self.fc_entry.grid(row=4, column=1, sticky="ew", pady=3)
        ttk.Label(cfg_frame, text="F1 (Hz):").grid(row=5, column=0, sticky="w", pady=3)
        self.f1_var = tk.StringVar(value="1000")
        self.f1_entry = ttk.Entry(cfg_frame, textvariable=self.f1_var, width=20)
        self.f1_entry.grid(row=5, column=1, sticky="ew", pady=3)
        ttk.Label(cfg_frame, text="F2 (Hz):").grid(row=6, column=0, sticky="w", pady=3)
        self.f2_var = tk.StringVar(value="2000")
        self.f2_entry = ttk.Entry(cfg_frame, textvariable=self.f2_var, width=20)
        self.f2_entry.grid(row=6, column=1, sticky="ew", pady=3)
        cfg_frame.columnconfigure(1, weight=1)
        out_frame = ttk.LabelFrame(left, text="Output Files", padding=8)
        out_frame.pack(fill="x", pady=4)
        ttk.Label(out_frame, text="Coefficients File:").grid(row=0, column=0, sticky="w", pady=3)
        self.coef_path_var = tk.StringVar(value="FIR_Coefficients.txt")
        ttk.Entry(out_frame, textvariable=self.coef_path_var, width=24).grid(row=0, column=1, sticky="ew", pady=3)
        ttk.Label(out_frame, text="Filtered Signal File:").grid(row=1, column=0, sticky="w", pady=3)
        self.filt_path_var = tk.StringVar(value="Filtered_Signal.txt")
        ttk.Entry(out_frame, textvariable=self.filt_path_var, width=24).grid(row=1, column=1, sticky="ew", pady=3)
        out_frame.columnconfigure(1, weight=1)
        btn_frame = ttk.Frame(left)
        btn_frame.pack(fill="x", pady=10)
        ttk.Button(btn_frame, text="Design & Apply Filter", command=self._run_filter).pack(fill="x", pady=3)
        ttk.Button(btn_frame, text="Clear Plots", command=self._clear_plots).pack(fill="x", pady=3)
        ttk.Button(btn_frame, text="Exit", command=self.root.destroy).pack(fill="x", pady=3)
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(left, textvariable=self.status_var, foreground="blue", wraplength=280).pack(pady=6)
        self.fig = self.Figure(figsize=(7.5, 8), dpi=100)
        self.ax1 = self.fig.add_subplot(311)
        self.ax2 = self.fig.add_subplot(312)
        self.ax3 = self.fig.add_subplot(313)
        self.fig.tight_layout(pad=3.0)
        self.canvas = self.FigureCanvasTkAgg(self.fig, master=right)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self._update_fields()
        self._clear_plots()

    def _browse_signal(self):
        path = self.filedialog.askopenfilename(
            title="Select Input Signal",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
        )
        if path:
            self.input_path_var.set(path)

    def _update_fields(self, event=None):
        selected = self.filter_type_var.get()
        if selected in ("Low Pass", "High Pass"):
            self.fc_entry.configure(state="normal")
            self.f1_entry.configure(state="disabled")
            self.f2_entry.configure(state="disabled")
        else:
            self.fc_entry.configure(state="disabled")
            self.f1_entry.configure(state="normal")
            self.f2_entry.configure(state="normal")

    def _clear_plots(self):
        for ax in (self.ax1, self.ax2, self.ax3):
            ax.clear()
            ax.grid(True)
        self.ax1.set_title("Input Signal")
        self.ax2.set_title("FIR Coefficients")
        self.ax3.set_title("Filtered Signal")
        self.ax1.set_xlabel("Index")
        self.ax2.set_xlabel("Index")
        self.ax3.set_xlabel("Index")
        self.ax1.set_ylabel("Amplitude")
        self.ax2.set_ylabel("Amplitude")
        self.ax3.set_ylabel("Amplitude")
        self.fig.tight_layout(pad=3.0)
        self.canvas.draw()
        self.status_var.set("Plots cleared")

    def _run_filter(self):
        try:
            path = self.input_path_var.get().strip()
            if not path:
                raise ValueError("Please select an input signal file.")
            self.input_indices, self.input_samples = read_signal(path)
            fs = float(self.fs_var.get())
            attenuation = float(self.att_var.get())
            transition = float(self.trans_var.get())
            selected = self.filter_type_var.get().lower()
            fc = f1 = f2 = None
            if selected in ("low pass", "high pass"):
                fc = float(self.fc_var.get())
            else:
                f1 = float(self.f1_var.get())
                f2 = float(self.f2_var.get())
            self.coef_indices, self.coefficients, window_name = design_fir(
                selected, fs, attenuation, transition, fc=fc, f1=f1, f2=f2
            )
            self.output_indices, self.output_samples = filter_signal(
                self.input_indices, self.input_samples, self.coefficients, self.coef_indices
            )
            save_coefficients(self.coef_path_var.get(), self.coef_indices, self.coefficients)
            save_signal(self.filt_path_var.get(), self.output_indices, self.output_samples)
            self._update_plots()
            msg = (
                f"Filter: {selected.title()}\n"
                f"Window: {window_name}\n"
                f"Number of taps: {len(self.coefficients)}\n"
                f"Filter order: {len(self.coefficients) - 1}\n"
                f"Output samples: {len(self.output_samples)}"
            )
            self.status_var.set(
                f"Done | {window_name} | taps={len(self.coefficients)}"
            )
            self.messagebox.showinfo("Success", msg)
        except Exception as exc:
            self.messagebox.showerror("Error", str(exc))
            self.status_var.set("Error occurred")

    def _update_plots(self):
        self.ax1.clear()
        self.ax2.clear()
        self.ax3.clear()
        self.ax1.plot(self.input_indices, self.input_samples, color="C0")
        self.ax1.set_title("Input Signal")
        self.ax1.set_xlabel("Index")
        self.ax1.set_ylabel("Amplitude")
        self.ax1.grid(True)
        self.ax2.plot(self.coef_indices, self.coefficients, color="C1")
        self.ax2.set_title("FIR Coefficients")
        self.ax2.set_xlabel("Index")
        self.ax2.set_ylabel("Amplitude")
        self.ax2.grid(True)
        self.ax3.plot(self.output_indices, self.output_samples, color="C2")
        self.ax3.set_title("Filtered Signal")
        self.ax3.set_xlabel("Index")
        self.ax3.set_ylabel("Amplitude")
        self.ax3.grid(True)
        self.fig.tight_layout(pad=3.0)
        self.canvas.draw()


def main():
    import tkinter as tk
    root = tk.Tk()
    app = FIRFilterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
