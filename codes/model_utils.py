# codes/model_utils.py

import os

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "dqn trained models")

def list_models():
    if not os.path.isdir(MODEL_DIR):
        return []
    return sorted(f for f in os.listdir(MODEL_DIR) if f.endswith(".zip"))

def get_latest_model():
    models = list_models()
    return models[-1] if models else None
