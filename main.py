# main.py

import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk

from codes.model_utils        import list_models, get_latest_model
from codes.environment_config import EnvironmentConfigFrame
from codes.hyperparams        import HyperparamConfigFrame
from codes.table_viewer       import TableViewerFrame
from codes.plot_viewer        import PlotViewerFrame
from codes.train_validate     import train, validate

# Paths for icons
LOGO_PNG = os.path.join(os.getcwd(), "logo.png")
LOGO_ICO = os.path.join(os.getcwd(), "logo.ico")

# Convert logo.png → logo.ico for Windows taskbar icon
if os.path.exists(LOGO_PNG):
    try:
        img = Image.open(LOGO_PNG)
        img.save(LOGO_ICO, format="ICO", sizes=[(256,256),(128,128),(64,64),(32,32)])
    except Exception as e:
        print("Warning: could not create ICO:", e)

class ProgressIndicatorFrame(ttk.LabelFrame):
    """Horizontal gradient bar (red→yellow→green) with percentage text."""
    BAR_WIDTH  = 300
    BAR_HEIGHT = 25

    def __init__(self, master, **kwargs):
        super().__init__(master, text="Progress", **kwargs)
        self.canvas = tk.Canvas(self, width=self.BAR_WIDTH, height=self.BAR_HEIGHT,
                                highlightthickness=1, relief="sunken")
        self.canvas.pack(padx=10, pady=10)
        self.bar = self.canvas.create_rectangle(0, 0, 0, self.BAR_HEIGHT,
                                                 fill="#ff0000", width=0)
        self.text = self.canvas.create_text(self.BAR_WIDTH//2,
                                            self.BAR_HEIGHT//2,
                                            text="0%", font=("Arial", 12, "bold"))

    def update_progress(self, fraction: float):
        fraction = max(0.0, min(1.0, fraction))
        pct = int(fraction * 100)
        if fraction <= 0.5:
            r, g = 255, int((fraction/0.5)*255)
        else:
            g, r = 255, int(((1-fraction)/0.5)*255)
        color = f"#{r:02x}{g:02x}00"
        w = int(self.BAR_WIDTH * fraction)
        self.canvas.coords(self.bar, 0, 0, w, self.BAR_HEIGHT)
        self.canvas.itemconfig(self.bar, fill=color)
        self.canvas.itemconfig(self.text, text=f"{pct}%")
        self.canvas.update_idletasks()

class MainApp(tk.Tk):
    def __init__(self):
        super().__init__()

        # Set taskbar icon
        if os.path.exists(LOGO_ICO):
            try:
                self.iconbitmap(LOGO_ICO)
            except Exception as e:
                print("Warning: could not set window icon:", e)

        self.title("Intelligent Energy Management System GUI Suite")
        self.geometry("900x600")
        self.stop_event = threading.Event()

        notebook = ttk.Notebook(self)
        notebook.pack(expand=True, fill="both")

        # Environment tab
        self.env_frame = EnvironmentConfigFrame(notebook)
        notebook.add(self.env_frame, text="Environment")

        # Train/Validate tab
        frame_tv = ttk.Frame(notebook)
        self._build_train_validate(frame_tv)
        notebook.add(frame_tv, text="Train / Validate")

        # Hyperparams tab
        frame_hp = HyperparamConfigFrame(notebook)
        notebook.add(frame_hp, text="Hyperparams")

        # Summary Table tab
        frame_tbl = TableViewerFrame(notebook)
        notebook.add(frame_tbl, text="Summary Table")

        # Plot tab
        frame_plot = PlotViewerFrame(notebook)
        notebook.add(frame_plot, text="Plot")

    def _build_train_validate(self, parent):
        ttk.Label(parent, text="Dataset (CSV):").grid(row=0, column=0, pady=5, sticky="w")
        self.data_path = tk.StringVar()
        ttk.Entry(parent, textvariable=self.data_path, width=50).grid(row=0, column=1, padx=5)
        ttk.Button(parent, text="Browse",
                   command=lambda: self.data_path.set(filedialog.askopenfilename()))\
            .grid(row=0, column=2, padx=5)

        self.mode = tk.StringVar(value="train")
        for i,m in enumerate(("train","validate","both")):
            ttk.Radiobutton(parent, text=m.title(),
                            variable=self.mode, value=m,
                            command=self._refresh_model_opts)\
               .grid(row=1, column=i, padx=5)

        ttk.Label(parent, text="Model:").grid(row=2, column=0, sticky="w")
        self.model_choice = ttk.Combobox(parent, values=list_models(),
                                         state="disabled", width=40)
        self.model_choice.grid(row=2, column=1, padx=5, sticky="w")
        ttk.Button(parent, text="Refresh Models",
                   command=self._refresh_model_list).grid(row=2, column=2, padx=5)
        self._refresh_model_opts()

        ttk.Button(parent, text="Run", command=self._on_run).grid(row=3, column=1, pady=10)

        self.progress    = ProgressIndicatorFrame(parent)
        self.stop_button = ttk.Button(parent, text="Stop",
                                      command=self._on_stop, state="disabled")
        self.progress.grid(row=4, column=1, pady=5)
        self.stop_button.grid(row=5, column=1)
        self.progress.grid_remove()
        self.stop_button.grid_remove()

    def _refresh_model_list(self):
        self.model_choice.config(values=list_models())
        self._refresh_model_opts()

    def _refresh_model_opts(self):
        has = get_latest_model() is not None
        if self.mode.get() in ("validate","both") and has:
            self.model_choice.config(state="readonly")
            self.model_choice.set(get_latest_model())
        else:
            self.model_choice.config(state="disabled")
            self.model_choice.set("")

    def _on_stop(self):
        self.stop_event.set()
        self.stop_button.config(state="disabled")

    def _on_run(self):
        dp = self.data_path.get().strip()
        if not dp:
            return messagebox.showerror("Error", "Select a dataset first")
        md, mp = self.mode.get(), self.model_choice.get()
        env_cfg = self.env_frame.get_config()

        self.stop_event.clear()
        self.progress.update_progress(0.0)
        self.progress.grid()
        self.stop_button.config(state="normal")
        self.stop_button.grid()

        def task():
            try:
                cb = lambda f: self.after(0, self.progress.update_progress, f)
                if md == "train":
                    train(dp, env_config=env_cfg,
                          progress_callback=cb, stop_event=self.stop_event)
                    self.after(0, self._refresh_model_list)
                elif md == "validate":
                    validate(dp, os.path.join("dqn trained models", mp),
                             env_config=env_cfg,
                             progress_callback=cb, stop_event=self.stop_event)
                else:
                    model_path = train(dp, env_config=env_cfg,
                                       progress_callback=cb, stop_event=self.stop_event)
                    self.after(0, self._refresh_model_list)
                    validate(dp, model_path,
                             env_config=env_cfg,
                             progress_callback=cb, stop_event=self.stop_event)
                messagebox.showinfo("Complete", "Operation completed successfully.")
            except Exception as e:
                messagebox.showerror("Error", str(e))
            finally:
                self.after(0, self.progress.grid_remove)
                self.after(0, self.stop_button.grid_remove)

        threading.Thread(target=task, daemon=True).start()

def show_splash_and_start():
    # Splash window
    splash = tk.Tk()
    splash.overrideredirect(True)

    # Load & resize startup image
    splash_path = os.path.join(os.getcwd(), "iEMS_logo.png")
    pil_img = Image.open(splash_path)
    pil_img = pil_img.resize((440, 500), Image.LANCZOS)
    splash_img = ImageTk.PhotoImage(pil_img)

    lbl = tk.Label(splash, image=splash_img, borderwidth=0)
    lbl.image = splash_img
    lbl.pack()

    # Center splash
    splash.update_idletasks()
    w, h = splash.winfo_width(), splash.winfo_height()
    x = (splash.winfo_screenwidth() - w) // 2
    y = (splash.winfo_screenheight() - h) // 2
    splash.geometry(f"{w}x{h}+{x}+{y}")

    # After 10 seconds, destroy splash and launch main window
    def start_main():
        splash.destroy()
        app = MainApp()
        app.mainloop()

    splash.after(10000, start_main)
    splash.mainloop()

if __name__ == "__main__":
    show_splash_and_start()
