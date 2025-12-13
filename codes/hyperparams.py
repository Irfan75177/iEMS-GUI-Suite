# codes/hyperparams.py

import tkinter as tk
from tkinter import ttk

class HyperparamConfigFrame(ttk.LabelFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, text="Training Settings", **kwargs)
        self._fields = {}
        params = [
            ("Timesteps",   "timesteps",   "100000"),
            ("Initial LR",  "lr_init",     "1e-4"),
            ("Final   LR",  "lr_final",    "1e-5"),
            ("Buffer Size", "buffer_size", "100000"),
            ("Expl. Fract", "expl_fract",  "0.8"),
            ("Expl. Final", "expl_eps",    "0.1"),
            ("Gamma",       "gamma",       "0.99"),
            ("Batch Size",  "batch_size",  "64"),
            ("Net Arch",    "net_arch",    "256,256"),
        ]
        for i, (label, key, default) in enumerate(params):
            ttk.Label(self, text=label).grid(row=i, column=0, sticky="w", padx=5, pady=2)
            ent = ttk.Entry(self)
            ent.insert(0, default)
            ent.grid(row=i, column=1, padx=5, pady=2)
            self._fields[key] = ent

    def get_params(self):
        raw = {k: v.get() for k, v in self._fields.items()}
        # convert types
        raw["timesteps"]      = int(raw["timesteps"])
        raw["lr_init"]        = float(raw["lr_init"])
        raw["lr_final"]       = float(raw["lr_final"])
        raw["buffer_size"]    = int(raw["buffer_size"])
        raw["expl_fract"]     = float(raw["expl_fract"])
        raw["expl_eps"]       = float(raw["expl_eps"])
        raw["gamma"]          = float(raw["gamma"])
        raw["batch_size"]     = int(raw["batch_size"])
        raw["net_arch"]       = [int(x.strip()) for x in raw["net_arch"].split(",")]
        return raw
