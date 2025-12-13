# codes/table_viewer.py

import tkinter as tk
from tkinter import ttk, filedialog
import pandas as pd

class TableViewerFrame(ttk.LabelFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, text="Validation Summary", **kwargs)
        ttk.Button(self, text="Load Results CSV", command=self.load_csv).pack(pady=5)
        self.tree = ttk.Treeview(self, columns=("Metric","Total","Average"), show="headings")
        for col in ("Metric","Total","Average"):
            self.tree.heading(col, text=col)
        self.tree.pack(expand=True, fill="both", padx=5, pady=5)

    def load_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV","*.csv")])
        if not path: return
        df = pd.read_csv(path)
        sums = df.sum(numeric_only=True)
        avgs = df.mean(numeric_only=True)
        self.tree.delete(*self.tree.get_children())
        for col in sums.index:
            self.tree.insert("", "end",
                             values=(col, f"{sums[col]:.2f}", f"{avgs[col]:.2f}"))
