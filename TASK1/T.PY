 
import numpy as np
import matplotlib.pyplot as plt
import os
import tkinter as tk
from tkinter import messagebox

folder = os.path.dirname(os.path.abspath(__file__))


def load_signal(filename):
    filepath = os.path.join(folder, filename)

    try:
        indices = []
        samples = []

        with open(filepath, "r") as file:
            file.readline()
            file.readline()
            file.readline()

            for line in file:
                parts = line.strip().split()

                if len(parts) >= 2:
                    indices.append(int(parts[0]))
                    samples.append(float(parts[1]))

        if not samples:
            raise ValueError("No signal data found")

        return np.array(indices), np.array(samples)

    except Exception as e:
        messagebox.showerror(
            "File Error",
            f"Error loading {filename}:\n{e}"
        )
        return None, None


def display_signal(indices, samples, title, representation="continuous"):
    plt.figure(figsize=(9, 4.5))

    if representation == "continuous":
        plt.plot(indices, samples)
        plt.title(title + " - Continuous")
    else:
        plt.stem(indices, samples)
        plt.title(title + " - Discrete")

    plt.xlabel("Sample Index")
    plt.ylabel("Amplitude")
    plt.grid(True)
    plt.tight_layout()
    plt.show()


def display_two_signals(indices1, samples1, indices2, samples2):
    plt.figure(figsize=(9, 4.5))

    plt.plot(indices1, samples1, label="Signal 1")
    plt.plot(indices2, samples2, label="Signal 2")

    plt.title("Signal 1 and Signal 2")
    plt.xlabel("Sample Index")
    plt.ylabel("Amplitude")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.show()


def add_signals(indices1, samples1, indices2, samples2):
    if len(samples1) != len(samples2):
        raise ValueError(
            "The two signals must have the same length."
        )

    return indices1.copy(), samples1 + samples2


def multiply_signal(indices, samples, constant):
    return indices.copy(), samples * constant


indices1, signal1 = load_signal("Signal1.txt")
indices2, signal2 = load_signal("Signal2.txt")
indices3, signal3 = load_signal("Signal3.txt")

if signal1 is None or signal2 is None or signal3 is None:
    exit()


def show_signal1_continuous():
    display_signal(indices1, signal1, "Signal 1", "continuous")


def show_signal1_discrete():
    display_signal(indices1, signal1, "Signal 1", "discrete")


def show_signal2_continuous():
    display_signal(indices2, signal2, "Signal 2", "continuous")


def show_signal2_discrete():
    display_signal(indices2, signal2, "Signal 2", "discrete")


def show_signal3_continuous():
    display_signal(indices3, signal3, "Signal 3", "continuous")


def show_signal3_discrete():
    display_signal(indices3, signal3, "Signal 3", "discrete")


def show_two_signals():
    display_two_signals(
        indices1,
        signal1,
        indices2,
        signal2
    )


def add_selected_signals():
    choice = add_choice.get()

    try:
        if choice == "1":
            result_indices, result_samples = add_signals(
                indices1,
                signal1,
                indices2,
                signal2
            )

            display_signal(
                result_indices,
                result_samples,
                "Signal 1 + Signal 2"
            )

        elif choice == "2":
            result_indices, result_samples = add_signals(
                indices1,
                signal1,
                indices3,
                signal3
            )

            display_signal(
                result_indices,
                result_samples,
                "Signal 1 + Signal 3"
            )

        else:
            messagebox.showwarning(
                "Invalid Choice",
                "Please select signals to add."
            )

    except ValueError as e:
        messagebox.showerror(
            "Addition Error",
            str(e)
        )


def multiply_selected_signal():
    signal_choice = multiply_choice.get()

    try:
        number = float(constant_entry.get())
    except ValueError:
        messagebox.showerror(
            "Invalid Number",
            "Please enter a valid constant."
        )
        return

    if signal_choice == "1":
        result_indices, result_samples = multiply_signal(
            indices1,
            signal1,
            number
        )

        display_signal(
            result_indices,
            result_samples,
            f"Signal 1 x {number}"
        )

    elif signal_choice == "2":
        result_indices, result_samples = multiply_signal(
            indices2,
            signal2,
            number
        )

        display_signal(
            result_indices,
            result_samples,
            f"Signal 2 x {number}"
        )

    elif signal_choice == "3":
        result_indices, result_samples = multiply_signal(
            indices3,
            signal3,
            number
        )

        display_signal(
            result_indices,
            result_samples,
            f"Signal 3 x {number}"
        )

    else:
        messagebox.showwarning(
            "Invalid Choice",
            "Please select a signal."
        )


def exit_program():
    root.destroy()


root = tk.Tk()
root.title("Signal Processing Framework")
root.geometry("950x850")
root.resizable(False, False)


title_label = tk.Label(
    root,
    text="Signal Processing Framework",
    font=("Arial", 20, "bold")
)

title_label.pack(pady=15)


display_frame = tk.LabelFrame(
    root,
    text="Display Signals",
    font=("Arial", 14, "bold"),
    padx=15,
    pady=12
)

display_frame.pack(
    padx=25,
    pady=8,
    fill="x"
)


signal1_frame = tk.LabelFrame(
    display_frame,
    text="Signal 1",
    font=("Arial", 11, "bold"),
    padx=10,
    pady=5
)

signal1_frame.pack(
    fill="x",
    pady=3
)


tk.Button(
    signal1_frame,
    text="Continuous",
    width=18,
    height=1,
    font=("Arial", 10),
    command=show_signal1_continuous
).pack(
    side="left",
    padx=15,
    pady=4
)


tk.Button(
    signal1_frame,
    text="Discrete",
    width=18,
    height=1,
    font=("Arial", 10),
    command=show_signal1_discrete
).pack(
    side="left",
    padx=15,
    pady=4
)


signal2_frame = tk.LabelFrame(
    display_frame,
    text="Signal 2",
    font=("Arial", 11, "bold"),
    padx=10,
    pady=5
)

signal2_frame.pack(
    fill="x",
    pady=3
)


tk.Button(
    signal2_frame,
    text="Continuous",
    width=18,
    height=1,
    font=("Arial", 10),
    command=show_signal2_continuous
).pack(
    side="left",
    padx=15,
    pady=4
)


tk.Button(
    signal2_frame,
    text="Discrete",
    width=18,
    height=1,
    font=("Arial", 10),
    command=show_signal2_discrete
).pack(
    side="left",
    padx=15,
    pady=4
)


signal3_frame = tk.LabelFrame(
    display_frame,
    text="Signal 3",
    font=("Arial", 11, "bold"),
    padx=10,
    pady=5
)

signal3_frame.pack(
    fill="x",
    pady=3
)


tk.Button(
    signal3_frame,
    text="Continuous",
    width=18,
    height=1,
    font=("Arial", 10),
    command=show_signal3_continuous
).pack(
    side="left",
    padx=15,
    pady=4
)


tk.Button(
    signal3_frame,
    text="Discrete",
    width=18,
    height=1,
    font=("Arial", 10),
    command=show_signal3_discrete
).pack(
    side="left",
    padx=15,
    pady=4
)


tk.Button(
    display_frame,
    text="Display Signal 1 and Signal 2",
    width=28,
    height=1,
    font=("Arial", 10, "bold"),
    command=show_two_signals
).pack(pady=8)


operations_frame = tk.Frame(root)

operations_frame.pack(
    padx=25,
    pady=8,
    fill="x"
)


add_frame = tk.LabelFrame(
    operations_frame,
    text="Add Signals",
    font=("Arial", 14, "bold"),
    padx=15,
    pady=12
)

add_frame.pack(
    side="left",
    padx=(0, 7),
    fill="both",
    expand=True
)


add_choice = tk.StringVar()


tk.Radiobutton(
    add_frame,
    text="Signal 1 + Signal 2",
    variable=add_choice,
    value="1",
    font=("Arial", 10)
).pack(
    anchor="w",
    pady=3
)


tk.Radiobutton(
    add_frame,
    text="Signal 1 + Signal 3",
    variable=add_choice,
    value="2",
    font=("Arial", 10)
).pack(
    anchor="w",
    pady=3
)


tk.Button(
    add_frame,
    text="Add Selected Signals",
    width=20,
    height=1,
    font=("Arial", 10, "bold"),
    command=add_selected_signals
).pack(pady=8)


multiply_frame = tk.LabelFrame(
    operations_frame,
    text="Multiply Signal by Constant",
    font=("Arial", 14, "bold"),
    padx=15,
    pady=12
)

multiply_frame.pack(
    side="left",
    padx=(7, 0),
    fill="both",
    expand=True
)


multiply_choice = tk.StringVar()


tk.Radiobutton(
    multiply_frame,
    text="Signal 1",
    variable=multiply_choice,
    value="1",
    font=("Arial", 10)
).pack(
    anchor="w",
    pady=2
)


tk.Radiobutton(
    multiply_frame,
    text="Signal 2",
    variable=multiply_choice,
    value="2",
    font=("Arial", 10)
).pack(
    anchor="w",
    pady=2
)


tk.Radiobutton(
    multiply_frame,
    text="Signal 3",
    variable=multiply_choice,
    value="3",
    font=("Arial", 10)
).pack(
    anchor="w",
    pady=2
)


tk.Label(
    multiply_frame,
    text="Enter Constant:",
    font=("Arial", 10, "bold")
).pack(pady=(5, 2))


constant_entry = tk.Entry(
    multiply_frame,
    width=20,
    font=("Arial", 10)
)

constant_entry.pack()


tk.Button(
    multiply_frame,
    text="Multiply Selected Signal",
    width=20,
    height=1,
    font=("Arial", 10, "bold"),
    command=multiply_selected_signal
).pack(pady=8)


tk.Button(
    root,
    text="Exit",
    width=20,
    height=1,
    font=("Arial", 11, "bold"),
    command=exit_program
).pack(pady=12)


root.mainloop()
 
