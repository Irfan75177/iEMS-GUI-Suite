# codes/environment.py

import numpy as np
import pandas as pd

class EnergyEnv:
    """
    Custom Energy Management Environment.
    Accepts:
      - data: a pandas DataFrame with columns ['Load','PV','Tou_Tariff','FiT','H2_Tariff','Day','Hour', optionally 'Emission_factor']
      - config: dict from EnvironmentConfigFrame.get_config()
    """
    def __init__(self, data: pd.DataFrame, config: dict = None):
        # --- Data & steps ---
        self.data = data.reset_index(drop=True)
        self.max_steps = len(self.data)

        # --- Default specs ---
        # Battery
        default_batt = {
            "capacity": 5500.0,  # kWh
            "c_rate":   0.5,     # C-rate
            "soc_min":  20.0,    # percent
            "soc_max":  80.0,    # percent
            "efficiency": 0.95
        }
        # Fuel Cell / H2
        default_fc = {
            "electrolysis": 32.0,  # kWh per kg H2
            "efficiency":   0.5,   # fuel cell eff
            "tank":         3000.0 # kg
        }

        # --- Override with config if provided ---
        cfg = config or {}
        src_cfg = cfg.get("sources", {})

        # Battery overrides
        if "battery" in src_cfg:
            b = src_cfg["battery"]
            self.battery_capacity = float(b["capacity"])
            self.c_rate           = float(b["c_rate"])
            self.soc_min          = float(b["soc_min"])/100 * self.battery_capacity
            self.soc_max          = float(b["soc_max"])/100 * self.battery_capacity
            self.efficiency       = float(b["efficiency"])
        else:
            self.battery_capacity = default_batt["capacity"]
            self.c_rate           = default_batt["c_rate"]
            self.soc_min          = default_batt["soc_min"]/100 * self.battery_capacity
            self.soc_max          = default_batt["soc_max"]/100 * self.battery_capacity
            self.efficiency       = default_batt["efficiency"]

        # H2 / Fuel cell overrides
        if "fuel_cell" in src_cfg:
            f = src_cfg["fuel_cell"]
            self.energy_per_kg_H2    = float(f["electrolysis"])
            self.fuel_cell_efficiency = float(f["efficiency"])
            self.h2_storage_capacity  = float(f["tank"])
            self.h2_capacity          = self.h2_storage_capacity  # reference for power
        else:
            self.energy_per_kg_H2     = default_fc["electrolysis"]
            self.fuel_cell_efficiency = default_fc["efficiency"]
            self.h2_storage_capacity  = default_fc["tank"]
            self.h2_capacity          = 2000.0  # default kW

        # --- Other defaults ---
        self.max_charge_discharge_power = self.c_rate * self.battery_capacity
        self.h2_storage = 0.0

        # Emission factor
        if "Emission_factor" in self.data.columns:
            self.emission_factor = None
        else:
            self.emission_factor = 0.5  # g/kWh

        # Composite metric weights (defaults)
        self.cost_weight     = 1.0
        self.emission_weight = 0.2

        # Grid charge fraction
        self.grid_charge_fraction = 0.5

        # --- Normalization references ---
        self.max_power = max(
            self.data['Load'].max(),
            self.data['PV'].max(),
            self.max_charge_discharge_power,
            self.h2_capacity
        )
        self.load_max = self.data['Load'].max()
        self.pv_max   = self.data['PV'].max()
        self.tou_max  = self.data['Tou_Tariff'].max()
        self.fit_max  = self.data['FiT'].max()
        self.h2_max   = self.data['H2_Tariff'].max()

        # Initialize state
        self.reset()

    def reset(self):
        """Reset environment to time step 0."""
        self.current_step = 0
        self.done = False
        self.total_reward = 0.0
        # Start at 50% SoC
        self.soc = 0.5 * self.battery_capacity
        self.h2_storage = 0.0
        return self._get_state()

    def _get_state(self):
        """Return normalized state vector of length 9."""
        row = self.data.iloc[self.current_step]
        return np.array([
            row['Load']         / self.max_power,
            row['PV']           / self.max_power,
            row['Tou_Tariff']   / self.tou_max,
            row['FiT']          / self.fit_max,
            row['H2_Tariff']    / self.h2_max,
            self.soc           / self.battery_capacity,
            self.h2_storage    / self.h2_storage_capacity,
            row['Day']         / 6.0,
            row['Hour']        / 23.0
        ], dtype=np.float32)

    def get_feasible_actions(self):
        """
        Returns list of action indices:
          0: do nothing
          1: battery -> load
          2: PV -> battery
          3: PV -> H2
          4: H2 -> load
          5: grid -> battery
          6: H2 -> battery
          7: grid -> load
        """
        row = self.data.iloc[self.current_step]
        feasible = [0]
        # battery -> load
        if self.soc > self.soc_min + 1e-6:
            feasible.append(1)
        # PV -> battery
        if self.soc < self.soc_max - 1e-6:
            feasible.append(2)
        # PV -> H2
        if row['PV'] > 0:
            feasible.append(3)
        # H2 -> load
        if self.h2_storage > 1e-6:
            feasible.append(4)
            feasible.append(6)  # H2 -> battery
        # grid -> battery
        if self.soc < self.soc_max - 1e-6:
            feasible.append(5)
        # grid -> load
        if row['Load'] > 0:
            feasible.append(7)
        return feasible

    def step(self, action: int):
        """
        Execute action, return (next_state, reward, done, info)
        """
        if self.done:
            return np.zeros(9, dtype=np.float32), 0.0, True, {}

        row = self.data.iloc[self.current_step]
        load, pv = float(row['Load']), float(row['PV'])
        tou, fit, h2_tariff = float(row['Tou_Tariff']), float(row['FiT']), float(row['H2_Tariff'])

        # 1) PV -> load
        pv_to_load = min(pv, load)
        load_rem = load - pv_to_load
        pv_rem  = pv - pv_to_load

        # Initialize flows
        info = {k: 0.0 for k in [
            'pv_to_load','pv_to_battery','pv_to_grid',
            'battery_to_load','grid_to_load','grid_to_battery',
            'h2_to_load','hydrogen_produced','h2_to_battery',
            'h2_to_load_purchased','H2_Purchased_kg'
        ]}

        H2_cost = 0.0
        fc_eff = self.fuel_cell_efficiency

        # Apply chosen action
        if action == 1:  # battery -> load
            avail = (self.soc - self.soc_min) * self.efficiency
            info['battery_to_load'] = min(load_rem, avail)
            self.soc -= info['battery_to_load'] / self.efficiency
            load_rem -= info['battery_to_load']

        elif action == 2:  # PV -> battery
            info['pv_to_battery'] = pv_rem
            self.soc += info['pv_to_battery'] * self.efficiency
            pv_rem = 0.0

        elif action == 3:  # PV -> H2
            info['hydrogen_produced'] = pv_rem / self.energy_per_kg_H2
            self.h2_storage = min(self.h2_storage + info['hydrogen_produced'],
                                   self.h2_storage_capacity)
            pv_rem = 0.0

        elif action == 4:  # H2 -> load
            avail_h2e = self.h2_storage * self.energy_per_kg_H2
            info['h2_to_load'] = min(load_rem, avail_h2e)
            used = info['h2_to_load'] / self.energy_per_kg_H2
            self.h2_storage -= used
            load_rem -= info['h2_to_load']

        elif action == 5:  # grid -> battery
            cap = self.soc_max - self.soc
            charge = cap * self.grid_charge_fraction
            info['grid_to_battery'] = charge / self.efficiency
            self.soc += charge

        elif action == 6:  # H2 -> battery via FC
            avail_h2e = self.h2_storage * self.energy_per_kg_H2
            cap_rem = self.soc_max - self.soc
            conv = min(avail_h2e, cap_rem)
            info['h2_to_battery'] = conv * fc_eff
            self.soc += info['h2_to_battery']
            used = conv / self.energy_per_kg_H2
            self.h2_storage -= used

        elif action == 7:  # grid -> load
            info['grid_to_load'] = load_rem
            load_rem = 0.0

        # Remaining flows
        info['pv_to_grid'] = pv_rem
        info['grid_to_load'] = info.get('grid_to_load', load_rem)

        # Cost & emissions
        grid_cost = (info['grid_to_load'] + info['grid_to_battery']) * tou
        pv_rev    = info['pv_to_grid'] * fit
        bill      = grid_cost - pv_rev + H2_cost

        if 'Emission_factor' in row:
            efact = float(row['Emission_factor'])/1000.0
        else:
            efact = self.emission_factor/1000.0
        emissions = (info['grid_to_load'] + info['grid_to_battery']) * efact

        # Composite & reward
        composite = self.cost_weight * bill + self.emission_weight * emissions
        max_b = self.max_power * max(self.tou_max, self.h2_max) or 1.0
        reward = - composite / max_b
        self.total_reward += reward

        # Update SoC bounds
        self.soc = np.clip(self.soc, self.soc_min, self.soc_max)
        self.current_step += 1
        self.done = (self.current_step >= self.max_steps)

        # Info extras
        info.update({
            'Purchase': grid_cost,
            'Sell':     pv_rev,
            'Bill':     bill,
            'Emissions':emissions,
            'SoC (%)':  self.soc/self.battery_capacity*100,
            'H2_Storage (%)': self.h2_storage/self.h2_storage_capacity*100
        })

        next_state = self._get_state() if not self.done else np.zeros(9, dtype=np.float32)
        return next_state, reward, self.done, info
