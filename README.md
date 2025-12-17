# iEMS GUI Suite (Intelligent Energy Management System GUI Suite)

A desktop **GUI application** that allows anyone to **configure an Energy Management System (EMS) environment**, **train and validate EMS-related models**, and **visualize results** using simple point-and-click controls — **no hard-end coding experience needed**.

**Designed by: Tayyab Tahir**.  
**Contributed by: Muhammad Irfan**

<img width="480" height="640" alt="iEMS_logo" src="https://github.com/user-attachments/assets/b7d96032-6953-4a39-a4e9-b1049523e5ab" />


---

## ✨ What you can do with iEMS GUI Suite

From a single GUI, you can:

- **Configure the EMS environment** using click options (Environment tab)
- **Set hyperparameters** from the GUI (Hyperparams tab)
- **Select a dataset (CSV)**
- **Train** a model, **Validate** a model, or **Train + Validate** in one workflow
- **View a summary table** of results (Summary Table tab)
- **Visualize outputs/metrics** using plots (Plot tab)
- Monitor progress with a **percentage progress bar**
- **Stop** a running job from the GUI

---

## 🧩 GUI Tabs (as implemented)

- **Environment** — Configure the environment settings used for training/validation
- **Train / Validate**
  - Browse & select **CSV dataset**
  - Choose mode: **Train / Validate / Both**
  - Pick model for validation (auto-loads latest when available)
  - Run + Stop controls with progress indicator
- **Hyperparams** — Hyperparameter configuration (GUI)
- **Summary Table** — Display results in table format
- **Plot** — Visualize outputs in plots

---
## ✅ Requirements
  - **Python >= 3.10**
  - **Tkinter** (usually included with Python on Windows/macOS; may require python3-tk on Linux)
  - **Pillow** (for images and splash screen)
---
## ▶️ How to Run
From the repository root:

Run: `python main.py`

---
## 🧭 How to Use (Typical Workflow)

### 1) Configure the Environment
Open the Environment tab and set the environment configuration using GUI controls.
### 2) Select Dataset
Go to Train / Validate tab → click Browse → select your CSV dataset.
### 3) Choose Mode
Pick one:
  - **Train:** train a new model using the selected dataset
  - **Validate:**  validate a saved model
  - **Both:**  train first, then validate automatically
### 4) Run
Click **Run** to start  
Use **Stop** anytime to interrupt the process
### 5) Review Results
  - **Summary Table** tab for tabular outputs
  - **Plot** tab for visualization
   
---
## 📁 Recommended Repository Structure

> Your repo can look like this (matches the app’s design):

```text
iEMS-GUI-Suite/
│── main.py
│── codes/
│   ├── environment_config.py
│   ├── hyperparams.py
│   ├── model_utils.py
│   ├── table_viewer.py
│   ├── plot_viewer.py
│   └── train_validate.py
│── dataset.csv                  # optional example dataset
│── iEMS_logo.png                # splash/startup image (IMPORTANT)
│── logo.png                     # used to generate logo.ico automatically
│── logo.ico                     # generated for Windows icon (optional)
│── dqn trained models/          # saved models (often large)
│── Results/                     # outputs (optional)
│── tb_logs/                     # logs (optional)
│── env.json                     # local config (avoid committing if sensitive)
```

## 👤 Creator and Contributor
**Tayyab Tahir**  
[LinkedIn](https://www.linkedin.com/in/tayyab-tahir-99ab74162/)  
**Muhammad Irfan**  
[LinkedIn](https://www.linkedin.com/in/dr-engr-muhammad-irfan-943ba936/)  

## 📌 License
Copyright (c) 2025 Tayyab Tahir & Muhammad Irfan. All rights reserved.
