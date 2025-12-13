# codes/plot_viewer.py

import tkinter as tk
from tkinter import ttk, filedialog, colorchooser, messagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import pandas as pd

class PlotViewerFrame(ttk.LabelFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, text="Custom Plot", **kwargs)
        self.df = None
        # Each series: x, y, color, style, width
        self.series = []
        self.fig = None

        # Left controls / right plot notebook
        self.controls   = ttk.Frame(self)
        self.plot_panel = ttk.Frame(self)
        self.controls.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        self.plot_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.plot_panel.rowconfigure(0, weight=1)
        self.plot_panel.columnconfigure(0, weight=1)

        # Notebook for multiple plots
        self.plot_notebook = ttk.Notebook(self.plot_panel)
        self.plot_notebook.grid(row=0, column=0, sticky="nsew")
        self.add_plot_tab()

        # --- Controls ---
        r = 0
        # Plot title entry
        ttk.Label(self.controls, text="Title:").grid(row=r, column=0, sticky="w")
        self.title_entry = ttk.Entry(self.controls)
        self.title_entry.grid(row=r, column=1, sticky="ew")
        r += 1

        # Load CSV
        ttk.Button(self.controls, text="Load CSV", command=self.load_csv)\
            .grid(row=r, column=0, columnspan=2, sticky="ew")
        r += 1

        # X-Axis selector
        ttk.Label(self.controls, text="X-Axis:").grid(row=r, column=0, sticky="w")
        self.x_combo = ttk.Combobox(self.controls, state="disabled")
        self.x_combo.grid(row=r, column=1, sticky="ew")
        r += 1

        # Y-Axis selector
        ttk.Label(self.controls, text="Y-Axis:").grid(row=r, column=0, sticky="w")
        self.y_list = tk.Listbox(self.controls,
                                 selectmode="extended",
                                 height=5,
                                 exportselection=False,
                                 state="disabled")
        self.y_list.grid(row=r, column=1, sticky="ew")
        r += 1

        # Series add/remove
        ttk.Button(self.controls, text="Add Series",      command=self.add_series)\
            .grid(row=r, column=0, sticky="ew")
        ttk.Button(self.controls, text="Remove Selected", command=self.remove_series)\
            .grid(row=r, column=1, sticky="ew")
        r += 1

        # Change color / edit series
        ttk.Button(self.controls, text="Change Color",    command=self.change_color)\
            .grid(row=r, column=0, columnspan=2, sticky="ew")
        r += 1
        ttk.Button(self.controls, text="Edit Series",     command=self.open_edit_series_window)\
            .grid(row=r, column=0, columnspan=2, sticky="ew")
        r += 1

        # Series table with style & width
        self.tree = ttk.Treeview(self.controls,
                                 columns=("X","Y","Color","Style","Width"),
                                 show="headings", height=5)
        for col in ("X","Y","Color","Style","Width"):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=80, anchor="center")
        self.tree.grid(row=r, column=0, columnspan=2, pady=2)
        r += 1

        # Chart type
        ttk.Label(self.controls, text="Chart Type:").grid(row=r, column=0, sticky="w")
        self.chart_type = ttk.Combobox(self.controls,
                                       values=["line","bar","scatter","area","pie"],
                                       state="readonly")
        self.chart_type.current(0)
        self.chart_type.grid(row=r, column=1, sticky="ew")
        r += 1

        # Duration & aggregation
        ttk.Label(self.controls, text="Duration:").grid(row=r, column=0, sticky="w")
        self.duration = ttk.Combobox(self.controls,
                                     values=["AsIs","Weekly","Monthly"],
                                     state="readonly")
        self.duration.current(0)
        self.duration.grid(row=r, column=1, sticky="ew")
        r += 1

        ttk.Label(self.controls, text="Agg Func:").grid(row=r, column=0, sticky="w")
        self.agg = ttk.Combobox(self.controls,
                                values=["sum","mean"],
                                state="readonly")
        self.agg.current(0)
        self.agg.grid(row=r, column=1, sticky="ew")
        r += 1

        # Axis labels
        ttk.Label(self.controls, text="X Label:").grid(row=r, column=0, sticky="w")
        self.xlab = ttk.Entry(self.controls)
        self.xlab.grid(row=r, column=1, sticky="ew")
        r += 1
        ttk.Label(self.controls, text="Y Label:").grid(row=r, column=0, sticky="w")
        self.ylab = ttk.Entry(self.controls)
        self.ylab.grid(row=r, column=1, sticky="ew")
        r += 1

        # Grid toggle
        self.grid_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.controls, text="Show Grid", variable=self.grid_var)\
            .grid(row=r, column=0, columnspan=2, sticky="w")
        r += 1

        # Layout selector
        ttk.Label(self.controls, text="Layout:").grid(row=r, column=0, sticky="w")
        self.layout_combo = ttk.Combobox(self.controls,
                                         values=["Single","Subplot"],
                                         state="readonly")
        self.layout_combo.current(0)
        self.layout_combo.grid(row=r, column=1, sticky="ew")
        self.layout_combo.bind("<<ComboboxSelected>>", self.toggle_layout_fields)
        r += 1

        # Subplot grid size
        ttk.Label(self.controls, text="Rows:").grid(row=r, column=0, sticky="w")
        self.rows_spin = tk.Spinbox(self.controls, from_=1, to=10, width=5, state="disabled")
        self.rows_spin.grid(row=r, column=1, sticky="w")
        r += 1
        ttk.Label(self.controls, text="Cols:").grid(row=r, column=0, sticky="w")
        self.cols_spin = tk.Spinbox(self.controls, from_=1, to=10, width=5, state="disabled")
        self.cols_spin.grid(row=r, column=1, sticky="w")
        r += 1

        # Plot / Save / Tabs / Legend-edit
        ttk.Button(self.controls, text="Plot",        command=self.make_plot)\
            .grid(row=r, column=0, sticky="ew")
        ttk.Button(self.controls, text="Save Plot",   command=self.save_plot)\
            .grid(row=r, column=1, sticky="ew")
        r += 1
        ttk.Button(self.controls, text="New Plot Tab", command=self.add_plot_tab)\
            .grid(row=r, column=0, sticky="ew")
        ttk.Button(self.controls, text="Edit Plot",    command=self.open_edit_window)\
            .grid(row=r, column=1, sticky="ew")

        self.controls.grid_columnconfigure(1, weight=1)

    def add_plot_tab(self):
        tab = ttk.Frame(self.plot_notebook)
        n = len(self.plot_notebook.tabs()) + 1
        self.plot_notebook.add(tab, text=f"Plot {n}")
        self.plot_notebook.select(tab)
        return tab

    def _draw_on_current_tab(self, fig):
        tab = self.plot_notebook.nametowidget(self.plot_notebook.select())
        for w in tab.winfo_children():
            w.destroy()
        canvas = FigureCanvasTkAgg(fig, master=tab)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        self.fig = fig

    def toggle_layout_fields(self, event=None):
        state = "normal" if self.layout_combo.get()=="Subplot" else "disabled"
        self.rows_spin.config(state=state)
        self.cols_spin.config(state=state)

    def load_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV","*.csv")])
        if not path: return
        self.df = pd.read_csv(path)
        cols = list(self.df.columns)
        self.x_combo.config(state="readonly", values=cols)
        self.y_list.config(state="normal")
        self.y_list.delete(0, "end")
        for c in cols:
            self.y_list.insert("end", c)
        self.series.clear()
        for iid in self.tree.get_children():
            self.tree.delete(iid)

    def add_series(self):
        xcol = self.x_combo.get().strip()
        for i in self.y_list.curselection():
            ycol = self.y_list.get(i)
            if any(s['x']==xcol and s['y']==ycol for s in self.series):
                continue
            entry = {'x':xcol, 'y':ycol,
                     'color':'#1f77b4',
                     'style':'solid',
                     'width':1.5}
            self.series.append(entry)
            self.tree.insert("", "end",
                             values=(entry['x'], entry['y'],
                                     entry['color'],
                                     entry['style'],
                                     entry['width']))

    def remove_series(self):
        for iid in self.tree.selection():
            xcol, ycol, *_ = self.tree.item(iid, "values")
            self.series = [s for s in self.series
                           if not (s['x']==xcol and s['y']==ycol)]
            self.tree.delete(iid)

    def change_color(self):
        sel = self.tree.selection()
        if not sel: return
        newc = colorchooser.askcolor()[1]
        if not newc: return
        for iid in sel:
            xcol,ycol,style,width = self.tree.item(iid,"values")[:4]
            for s in self.series:
                if s['x']==xcol and s['y']==ycol:
                    s['color'] = newc
            self.tree.set(iid, "Color", newc)

    def open_edit_series_window(self):
        sel = self.tree.selection()
        if len(sel)!=1:
            return messagebox.showwarning("Select One","Select exactly one series.")
        iid = sel[0]
        xcol,ycol,color,style,width = self.tree.item(iid,"values")

        dlg = tk.Toplevel(self); dlg.title("Edit Series")
        # Color
        ttk.Label(dlg, text="Color:").grid(row=0,column=0,sticky="w")
        color_var = tk.StringVar(value=color)
        def pick(): 
            c=colorchooser.askcolor()[1]
            if c: color_var.set(c)
        ttk.Button(dlg, text="Choose...", command=pick).grid(row=0,column=1,sticky="ew")
        # Style
        ttk.Label(dlg, text="Style:").grid(row=1,column=0,sticky="w")
        styles = ["solid","dashed","dotted","dashdot"]
        style_cb = ttk.Combobox(dlg, values=styles, state="readonly")
        style_cb.set(style); style_cb.grid(row=1,column=1,sticky="ew")
        # Width
        ttk.Label(dlg, text="Width:").grid(row=2,column=0,sticky="w")
        w_var = tk.DoubleVar(value=float(width))
        ttk.Spinbox(dlg, from_=0.5, to=10, increment=0.1, textvariable=w_var, width=5)\
            .grid(row=2,column=1,sticky="w")

        def apply():
            newc = color_var.get()
            newsty = style_cb.get()
            neww = w_var.get()
            for s in self.series:
                if s['x']==xcol and s['y']==ycol:
                    s.update({'color':newc,'style':newsty,'width':neww})
            self.tree.set(iid,"Color",newc)
            self.tree.set(iid,"Style",newsty)
            self.tree.set(iid,"Width",neww)
            dlg.destroy()

        ttk.Button(dlg, text="Apply", command=apply)\
            .grid(row=3,column=0,columnspan=2,pady=5)
        dlg.columnconfigure(1, weight=1)
        dlg.transient(self); dlg.grab_set()

    def make_plot(self):
        if self.df is None or not self.series:
            return
        df = self.df.copy()
        grouped = False
        title  = self.title_entry.get().strip()
        xlabel = self.xlab.get().strip()
        ylabel = self.ylab.get().strip()

        # Grouping
        if self.duration.get()!="AsIs":
            grouped = True
            dt = pd.to_datetime(df.iloc[:,0], errors="coerce")
            if self.duration.get()=="Weekly":
                idx = dt.dt.dayofweek+1; xlabel = xlabel or "Day (1–7)"
            else:
                idx = dt.dt.month; xlabel = xlabel or "Month (1–12)"
            ys = [s['y'] for s in self.series]
            df = df.assign(_grp=idx).groupby("_grp")[ys].agg(self.agg.get())

        layout = self.layout_combo.get()
        if layout=="Single":
            fig, ax = plt.subplots(figsize=(6,4))
            for s in self.series:
                x = df[s['x']] if not grouped else df.index
                y = df[s['y']]
                c, sty, w = s['color'], s['style'], s['width']
                ctype = self.chart_type.get()
                if ctype=="line":
                    ax.plot(x,y,label=s['y'],color=c,linestyle=sty,linewidth=w)
                elif ctype=="scatter":
                    ax.scatter(x,y,label=s['y'],color=c)
                elif ctype=="bar":
                    ax.bar(x,y,label=s['y'],color=c)
                elif ctype=="area":
                    ax.fill_between(x,y,label=s['y'],color=c,alpha=0.5)
                else:
                    ax.pie(y, labels=[str(v) for v in x],
                           colors=plt.cm.tab20.colors, autopct='%1.1f%%')
            if title:
                if layout=="Single":
                    ax.set_title(title)
                else:
                    fig.suptitle(title)
            if xlabel and ctype!="pie":
                ax.set_xlabel(xlabel)
            if ylabel and ctype!="pie":
                ax.set_ylabel(ylabel)
            if ctype!="pie":
                ax.legend()
                ax.grid(self.grid_var.get())
            fig.tight_layout()
        else:
            rows,cols = int(self.rows_spin.get()), int(self.cols_spin.get())
            fig, axes = plt.subplots(rows,cols,figsize=(4*cols,3*rows))
            axes_flat = axes.flatten() if hasattr(axes,"__iter__") else [axes]
            for idx, s in enumerate(self.series):
                if idx>=len(axes_flat): break
                ax = axes_flat[idx]
                x = df[s['x']] if not grouped else df.index
                y = df[s['y']]
                c, sty, w = s['color'], s['style'], s['width']
                ctype = self.chart_type.get()
                if ctype=="line":
                    ax.plot(x,y,color=c,linestyle=sty,linewidth=w)
                elif ctype=="scatter":
                    ax.scatter(x,y,color=c)
                elif ctype=="bar":
                    ax.bar(x,y,color=c)
                elif ctype=="area":
                    ax.fill_between(x,y,color=c,alpha=0.5)
                else:
                    ax.pie(y, labels=[str(v) for v in x],
                           colors=plt.cm.tab20.colors, autopct='%1.1f%%')
                if title:
                    fig.suptitle(title)
                    fig.subplots_adjust(top=0.9)
                if ctype!="pie":
                    ax.set_title(s['y'])
                    ax.set_xlabel(xlabel)
                    ax.set_ylabel(ylabel)
                    ax.grid(self.grid_var.get())
            for ax in axes_flat[len(self.series):]:
                fig.delaxes(ax)
            fig.tight_layout()

        self._draw_on_current_tab(fig)

    def save_plot(self):
        if not self.fig:
            messagebox.showwarning("No Plot","Generate a plot first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".png",
                                            filetypes=[("PNG","*.png"),
                                                       ("PDF","*.pdf")])
        if not path: return
        try:
            self.fig.savefig(path, bbox_inches="tight")
            messagebox.showinfo("Saved", f"Plot saved to:\n{path}")
        except Exception as e:
            messagebox.showerror("Save Error", str(e))

    def open_edit_window(self):
        """Edit legend location."""
        if not self.fig:
            messagebox.showwarning("No Plot","Generate a plot first.")
            return
        ax = self.fig.axes[0]
        dlg = tk.Toplevel(self); dlg.title("Edit Legend")
        ttk.Label(dlg, text="Legend Loc:").grid(row=0, column=0, sticky="w")
        locs = ["best","upper right","upper left","lower left","lower right",
                "right","center left","center right","lower center",
                "upper center","center"]
        loc_cb = ttk.Combobox(dlg, values=locs, state="readonly")
        loc_cb.set(ax.get_legend()._loc if ax.get_legend() else "best")
        loc_cb.grid(row=0, column=1, sticky="ew")
        def apply():
            lg = ax.get_legend()
            if lg:
                lg.set_loc(loc_cb.get())
            self._draw_on_current_tab(self.fig)
            dlg.destroy()
        ttk.Button(dlg, text="Apply", command=apply).grid(row=1, column=0, columnspan=2, pady=5)
        dlg.columnconfigure(1, weight=1)
        dlg.transient(self)
        dlg.grab_set()
