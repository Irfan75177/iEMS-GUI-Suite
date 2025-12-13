# codes/environment_config.py

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os

class EnvironmentConfigFrame(ttk.LabelFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, text="Environment", **kwargs)

        # — Load / Create buttons —
        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=0, column=0, sticky="w", padx=5, pady=5)
        ttk.Button(btn_frame, text="Load Environment", command=self.load_env)\
            .grid(row=0, column=0, padx=(0,10))
        ttk.Button(btn_frame, text="Create Environment", command=self.show_create_panel)\
            .grid(row=0, column=1)

        # — Scrollable form area —
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        canvas = tk.Canvas(self)
        canvas.grid(row=1, column=0, sticky="nsew")
        vsb = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        vsb.grid(row=1, column=1, sticky="ns")
        canvas.configure(yscrollcommand=vsb.set)

        self.create_panel = ttk.Frame(canvas)
        canvas.create_window((0,0), window=self.create_panel, anchor="nw")
        self.create_panel.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        self.create_panel.grid_columnconfigure(1, weight=1)

        r = 0
        # — Sources checkboxes —
        ttk.Label(self.create_panel, text="Sources:").grid(row=r, column=0, sticky="w")
        r += 1
        self.sources_vars = {}
        self.source_frames = {}
        for i,(lbl,key) in enumerate([
            ("PV", "pv"),
            ("Battery", "battery"),
            ("Wind", "wind"),
            ("Fuel Cell", "fuel_cell"),
        ]):
            var = tk.BooleanVar(value=False)
            cb = ttk.Checkbutton(
                self.create_panel, text=lbl, variable=var,
                command=lambda k=key: self.toggle_source(k)
            )
            cb.grid(row=r+i, column=0, sticky="w", pady=2)
            self.sources_vars[key] = var
        r += 4

        # — PV Settings —
        pv_f = ttk.LabelFrame(self.create_panel, text="PV Settings")
        pv_f.grid(row=r, column=0, sticky="w", padx=20, pady=2)
        ttk.Label(pv_f, text="Rating (kW):").grid(row=0, column=0, sticky="w")
        self.pv_rating = tk.DoubleVar(value=0.0)
        ttk.Entry(pv_f, textvariable=self.pv_rating).grid(row=0, column=1)
        pv_f.grid_remove()
        self.source_frames["pv"] = pv_f

        # — Battery Settings —
        batt_f = ttk.LabelFrame(self.create_panel, text="Battery Settings")
        batt_f.grid(row=r+1, column=0, sticky="w", padx=20, pady=2)
        batt_fields = [
            ("Capacity (kWh):", "batt_capacity", 0.0),
            ("C-rate:", "batt_crate", 0.0),
            ("SoC Min (%):", "batt_soc_min", 20.0),
            ("SoC Max (%):", "batt_soc_max", 80.0),
            ("Efficiency (0–1):", "batt_eff", 0.95),
        ]
        for i,(lbl,key,defv) in enumerate(batt_fields):
            ttk.Label(batt_f, text=lbl).grid(row=i, column=0, sticky="w")
            setattr(self, key, tk.DoubleVar(value=defv))
            ttk.Entry(batt_f, textvariable=getattr(self, key)).grid(row=i, column=1)
        batt_f.grid_remove()
        self.source_frames["battery"] = batt_f

        # — Wind Settings —
        wind_f = ttk.LabelFrame(self.create_panel, text="Wind Settings")
        wind_f.grid(row=r+2, column=0, sticky="w", padx=20, pady=2)
        ttk.Label(wind_f, text="Rating (kW):").grid(row=0, column=0, sticky="w")
        self.wind_rating = tk.DoubleVar(value=0.0)
        ttk.Entry(wind_f, textvariable=self.wind_rating).grid(row=0, column=1)
        wind_f.grid_remove()
        self.source_frames["wind"] = wind_f

        # — Fuel Cell Settings —
        fc_f = ttk.LabelFrame(self.create_panel, text="Fuel Cell Settings")
        fc_f.grid(row=r+3, column=0, sticky="w", padx=20, pady=2)
        fc_fields = [
            ("Rating (kW):", "fc_rating", 0.0),
            ("Tank (kg):", "fc_tank", 0.0),
            ("Electrolysis (kWh/kg):", "fc_electro", 32.0),
            ("Efficiency (0–1):", "fc_eff", 0.5),
        ]
        for i,(lbl,key,defv) in enumerate(fc_fields):
            ttk.Label(fc_f, text=lbl).grid(row=i, column=0, sticky="w")
            setattr(self, key, tk.DoubleVar(value=defv))
            ttk.Entry(fc_f, textvariable=getattr(self, key)).grid(row=i, column=1)
        fc_f.grid_remove()
        self.source_frames["fuel_cell"] = fc_f

        r += 4

        # — Objective Function Builder —
        ttk.Label(self.create_panel, text="Objective Function:").grid(row=r, column=0, sticky="w")
        r += 1
        self.obj_var    = tk.StringVar(value="")
        self.obj_opt    = tk.StringVar(value="minimize")
        self.obj_weight = tk.DoubleVar(value=1.0)

        ttk.Combobox(
            self.create_panel, textvariable=self.obj_var,
            values=["bill","emission","purchase","sell"],
            state="readonly", width=10
        ).grid(row=r, column=0, sticky="w")
        ttk.Combobox(
            self.create_panel, textvariable=self.obj_opt,
            values=["minimize","maximize"],
            state="readonly", width=10
        ).grid(row=r, column=1, sticky="w")
        ttk.Label(self.create_panel, text="Weight (0–1):").grid(row=r, column=2, sticky="w")
        ttk.Entry(self.create_panel, textvariable=self.obj_weight, width=5).grid(row=r, column=3, sticky="w")
        ttk.Button(self.create_panel, text="Add", command=self.add_objective).grid(row=r, column=4, padx=5)
        r += 1

        self.obj_list = []
        self.obj_eq   = tk.StringVar(value="Objective: —")
        ttk.Label(
            self.create_panel, textvariable=self.obj_eq
        ).grid(row=r, column=0, columnspan=5, sticky="w", pady=(0,5))
        r += 1

        # — Objectives List + Delete button —
        self.obj_lb = tk.Listbox(self.create_panel, height=4, width=50)
        self.obj_lb.grid(row=r, column=0, columnspan=3, sticky="w")
        ttk.Button(
            self.create_panel, text="Delete Objective", command=self.delete_objective
        ).grid(row=r, column=3, padx=5)
        r += 1

        # — Reward Equation Display —
        self.reward_eq = tk.StringVar(value=(
            "Reward = - (cost_weight·Bill + emission_weight·Emissions)"
            "/(max_power · max(ToU_max, H2_tariff_max))"
        ))
        ttk.Label(
            self.create_panel, textvariable=self.reward_eq
        ).grid(row=r, column=0, columnspan=5, sticky="w", pady=(0,10))
        r += 1

        # — Grid Options —
        ttk.Label(self.create_panel, text="Grid Options:").grid(row=r, column=0, sticky="w")
        r += 1
        self.grid_dir     = tk.StringVar(value="bidirectional")
        self.grid_penalty = tk.DoubleVar(value=0.0)
        ttk.Radiobutton(
            self.create_panel, text="Bidirectional", variable=self.grid_dir,
            value="bidirectional", command=self.update_actions
        ).grid(row=r, column=0, sticky="w")
        ttk.Radiobutton(
            self.create_panel, text="Unidirectional", variable=self.grid_dir,
            value="unidirectional", command=self.update_actions
        ).grid(row=r, column=1, sticky="w")
        r += 1
        ttk.Label(self.create_panel, text="Grid Penalty (0–1):").grid(row=r, column=0, sticky="w")
        ttk.Entry(self.create_panel, textvariable=self.grid_penalty, width=5).grid(row=r, column=1, sticky="w")
        r += 1

        # — Actions —
        ttk.Label(self.create_panel, text="Actions:").grid(row=r, column=0, sticky="w")
        r += 1
        ttk.Label(
            self.create_panel,
            text="Note: PV powers Load first; remaining load & sources use these actions."
        ).grid(row=r, column=0, columnspan=3, sticky="w", pady=(0,5))
        r += 1

        self.action_var = tk.StringVar(value="")
        self.action_cb  = ttk.Combobox(
            self.create_panel, textvariable=self.action_var,
            state="readonly", width=25
        )
        self.action_cb.grid(row=r, column=0, sticky="w")
        ttk.Button(self.create_panel, text="Add Action", command=self.add_action)\
            .grid(row=r, column=1, padx=5)
        ttk.Button(self.create_panel, text="Delete Action", command=self.del_action)\
            .grid(row=r, column=2, padx=5)
        r += 1

        self.actions = []
        self.actions_lb = tk.Listbox(self.create_panel, height=5, width=40)
        self.actions_lb.grid(row=r, column=0, columnspan=3, sticky="w")
        r += 1

        # — Save Environment —
        ttk.Button(
            self.create_panel, text="Save Environment", command=self.save_env
        ).grid(row=r, column=0, pady=10, sticky="w")

        # Precompute action combos
        self._all_combos = [
            f"{src} to {tgt}"
            for src in ("PV","Battery","Wind","Grid")
            for tgt in ("Load","Battery","H2","Grid")
            if src != tgt
        ]
        self.update_actions()

    def show_create_panel(self):
        self.create_panel.master.yview_moveto(0)

    def toggle_source(self, key):
        frame = self.source_frames[key]
        if self.sources_vars[key].get():
            frame.grid()
        else:
            frame.grid_remove()
        self.update_actions()

    def add_objective(self):
        v, o, w = self.obj_var.get(), self.obj_opt.get(), self.obj_weight.get()
        if not v:
            return
        self.obj_list.append((v, o, w))
        self.obj_lb.insert(tk.END, f"{v} ({o}, w={w})")
        self._update_obj_eq()

    def delete_objective(self):
        sel = list(self.obj_lb.curselection())
        for idx in reversed(sel):
            self.obj_lb.delete(idx)
            del self.obj_list[idx]
        self._update_obj_eq()

    def _update_obj_eq(self):
        terms = [f"{w}·{v}" for v,o,w in self.obj_list]
        p = self.grid_penalty.get()
        if p > 0:
            terms.append(f"{p}·grid_penalty")
        eq = " + ".join(terms) if terms else "—"
        self.obj_eq.set("Objective: " + eq)

    def update_actions(self):
        src_ok = {"Grid"}
        if self.sources_vars["pv"].get():       src_ok.add("PV")
        if self.sources_vars["battery"].get():  src_ok.add("Battery")
        if self.sources_vars["wind"].get():     src_ok.add("Wind")

        tgt_ok = {"Load","Grid"}
        if self.sources_vars["battery"].get():  tgt_ok.add("Battery")
        if self.sources_vars["fuel_cell"].get():tgt_ok.add("H2")

        vals = []
        for c in self._all_combos:
            src,_,tgt = c.partition(" to ")
            if src in src_ok and tgt in tgt_ok:
                if self.grid_dir.get()=="unidirectional" and tgt=="Grid":
                    continue
                vals.append(c)
        self.action_cb.config(values=vals)
        self.action_cb.set(vals[0] if vals else "")

    def add_action(self):
        a = self.action_var.get()
        if a and a not in self.actions:
            self.actions.append(a)
            self._refresh_actions()

    def del_action(self):
        sel = list(self.actions_lb.curselection())
        for idx in reversed(sel):
            del self.actions[idx]
        self._refresh_actions()

    def _refresh_actions(self):
        self.actions_lb.delete(0, tk.END)
        for i, a in enumerate(self.actions, 1):
            self.actions_lb.insert(tk.END, f"{i}. {a}")

    def get_config(self):
        """
        Return the current environment configuration as a dict,
        suitable for passing directly to your training code.
        """
        cfg = {"sources": {}, "objectives": [], "grid": {}, "actions": list(self.actions)}

        for key, var in self.sources_vars.items():
            if not var.get():
                continue
            if key == "pv":
                cfg["sources"]["pv"] = {"rating": self.pv_rating.get()}
            elif key == "battery":
                cfg["sources"]["battery"] = {
                    "capacity":   self.batt_capacity.get(),
                    "c_rate":     self.batt_crate.get(),
                    "soc_min":    self.batt_soc_min.get(),
                    "soc_max":    self.batt_soc_max.get(),
                    "efficiency": self.batt_eff.get()
                }
            elif key == "wind":
                cfg["sources"]["wind"] = {"rating": self.wind_rating.get()}
            else:  # fuel_cell
                cfg["sources"]["fuel_cell"] = {
                    "rating":      self.fc_rating.get(),
                    "tank":        self.fc_tank.get(),
                    "electrolysis":self.fc_electro.get(),
                    "efficiency":  self.fc_eff.get()
                }

        cfg["objectives"] = [
            {"var": v, "opt": o, "weight": w}
            for v, o, w in self.obj_list
        ]
        cfg["grid"] = {
            "direction": self.grid_dir.get(),
            "penalty":   self.grid_penalty.get()
        }

        return cfg

    def save_env(self):
        cfg = self.get_config()
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON","*.json")],
            initialdir=os.getcwd()
        )
        if not path:
            return
        with open(path, "w") as f:
            json.dump(cfg, f, indent=2)
        messagebox.showinfo("Saved", f"Environment saved to:\n{path}")

    def load_env(self):
        path = filedialog.askopenfilename(
            filetypes=[("JSON","*.json")],
            initialdir=os.getcwd()
        )
        if not path:
            return
        with open(path) as f:
            cfg = json.load(f)

        # reset scroll to top
        self.create_panel.master.yview_moveto(0)

        # load sources
        for key in self.sources_vars:
            on = key in cfg.get("sources", {})
            self.sources_vars[key].set(on)
            self.toggle_source(key)

        s = cfg.get("sources", {})
        if "pv" in s:
            self.pv_rating.set(s["pv"]["rating"])
        if "battery" in s:
            b = s["battery"]
            self.batt_capacity.set(b["capacity"])
            self.batt_crate.set(b["c_rate"])
            self.batt_soc_min.set(b["soc_min"])
            self.batt_soc_max.set(b["soc_max"])
            self.batt_eff.set(b["efficiency"])
        if "wind" in s:
            self.wind_rating.set(s["wind"]["rating"])
        if "fuel_cell" in s:
            f = s["fuel_cell"]
            self.fc_rating.set(f["rating"])
            self.fc_tank.set(f["tank"])
            self.fc_electro.set(f["electrolysis"])
            self.fc_eff.set(f["efficiency"])

        # load objectives
        self.obj_list = [(o["var"],o["opt"],o["weight"]) for o in cfg.get("objectives",[])]
        self.obj_lb.delete(0, tk.END)
        for v,o,w in self.obj_list:
            self.obj_lb.insert(tk.END, f"{v} ({o}, w={w})")
        self._update_obj_eq()

        # load grid
        g = cfg.get("grid", {})
        self.grid_dir.set(g.get("direction", "bidirectional"))
        self.grid_penalty.set(g.get("penalty", 0))
        self.update_actions()

        # load actions
        self.actions = cfg.get("actions", [])
        self._refresh_actions()

        messagebox.showinfo("Loaded", f"Environment loaded from:\n{path}")
