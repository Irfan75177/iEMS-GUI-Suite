# codes/train_validate.py

import os
import pandas as pd
import numpy as np
from datetime import datetime
from stable_baselines3 import DQN
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.callbacks import BaseCallback, CallbackList
from gymnasium import spaces
import gymnasium as gym
from codes.environment import EnergyEnv

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "dqn trained models")
os.makedirs(MODEL_DIR, exist_ok=True)

def timestamp():
    return datetime.now().strftime("%Y%m%d_%H%M%S")

class EnergyEnvGym(gym.Env):
    metadata = {"render.modes": ["human"]}

    def __init__(self, df: pd.DataFrame, env_config: dict):
        super().__init__()
        # Pass the GUI-generated config dict into your simulation
        self.env = EnergyEnv(df, env_config)
        self.observation_space = spaces.Box(0.0, 1.0, shape=(9,), dtype=np.float32)
        self.action_space      = spaces.Discrete(8)

    def reset(self, seed=None, options=None):
        obs = self.env.reset()
        return np.array(obs, dtype=np.float32), {}

    def step(self, action):
        s, r, done, info = self.env.step(action)
        return np.array(s, dtype=np.float32), r, done, False, info

class ProgressCallback(BaseCallback):
    def __init__(self, total_timesteps, progress_callback, stop_event=None, verbose=0):
        super().__init__(verbose)
        self.total_timesteps   = total_timesteps
        self.progress_callback = progress_callback
        self.stop_event        = stop_event

    def _on_step(self) -> bool:
        if self.stop_event and self.stop_event.is_set():
            return False
        frac = min(self.num_timesteps / self.total_timesteps, 1.0)
        try:
            self.progress_callback(frac)
        except Exception:
            pass
        return True

class TensorBoardLoggingCallback(BaseCallback):
    def _on_step(self) -> bool:
        reward = self.locals.get("rewards", [0])[0]
        self.logger.record("custom/reward", reward)
        loss = self.locals.get("loss", None)
        if loss is not None:
            self.logger.record("custom/loss", loss)
        return True

def linear_schedule(init, final):
    return lambda prog: final + (init - final) * prog

def train(
    data_path: str,
    env_config: dict,
    timesteps: int = None,
    progress_callback=None,
    stop_event=None,
    **kwargs
) -> str:
    """
    Trains a DQN on the CSV at data_path using the provided env_config dict.
    - data_path: path to the CSV dataset
    - env_config: dict returned by EnvironmentConfigFrame.get_config()
    - other kwargs: hyperparameters from the GUI
    Returns the .zip path of the saved model.
    """
    df = pd.read_csv(data_path)
    env = EnergyEnvGym(df, env_config)
    check_env(env, warn=True)

    total = timesteps or (len(df) * 200)
    model = DQN(
        "MlpPolicy",
        env,
        learning_rate=linear_schedule(
            kwargs.get("lr_init", 1e-4),
            kwargs.get("lr_final", 1e-5)
        ),
        buffer_size=kwargs.get("buffer_size", 100_000),
        exploration_fraction=kwargs.get("expl_fract", 0.8),
        exploration_final_eps=kwargs.get("expl_eps", 0.1),
        gamma=kwargs.get("gamma", 0.99),
        batch_size=kwargs.get("batch_size", 64),
        policy_kwargs=dict(net_arch=kwargs.get("net_arch", [256, 256])),
        verbose=1,
        tensorboard_log="./tb_logs/",
    )

    callbacks = [TensorBoardLoggingCallback()]
    if progress_callback:
        callbacks.append(ProgressCallback(total, progress_callback, stop_event))
    callback = CallbackList(callbacks)

    model.learn(total_timesteps=total, callback=callback)

    name = f"dqn_{timestamp()}"
    path = os.path.join(MODEL_DIR, name)
    model.save(path)
    return path + ".zip"

def validate(
    data_path: str,
    model_path: str,
    env_config: dict,
    progress_callback=None,
    stop_event=None
) -> str:
    """
    Validates a saved DQN model on the CSV at data_path using env_config.
    - data_path: path to the CSV dataset
    - model_path: path to the .zip model file
    - env_config: dict returned by EnvironmentConfigFrame.get_config()
    Returns the CSV of results.
    """
    model = DQN.load(model_path)
    df = pd.read_csv(data_path)
    env = EnergyEnvGym(df, env_config)

    obs, _ = env.reset()
    done = False
    records = []
    total = len(df)
    step_count = 0

    while not done:
        if stop_event and stop_event.is_set():
            break
        action, _ = model.predict(obs, deterministic=True)
        obs, _, done, _, info = env.step(action)
        info["Chosen_Action"] = action
        records.append(info)

        step_count += 1
        if progress_callback:
            progress_callback(step_count / total)

    out = df.join(pd.DataFrame(records))
    results_dir = os.path.join(".", "Results")
    os.makedirs(results_dir, exist_ok=True)
    out_name = os.path.join(
        results_dir,
        f"results_{os.path.basename(model_path).replace('.zip','')}.csv"
    )
    out.to_csv(out_name, index=False)
    return out_name
