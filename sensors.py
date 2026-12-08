"""Simulated farm sensors (no real hardware yet).

Replace `SensorSimulator.step` with a real reader (MQTT, serial, HTTP API)
later; the rest of the app only uses `history` and `latest`.
"""
import random
from datetime import datetime, timedelta

import pandas as pd

# metric: (label, unit, low, high, kind)
METRICS = {
    "soil_moisture": ("Soil moisture", "%", 25, 45, "soil"),
    "nitrogen": ("Nitrogen (N)", "ppm", 20, 50, "soil"),
    "phosphorus": ("Phosphorus (P)", "ppm", 15, 40, "soil"),
    "potassium": ("Potassium (K)", "ppm", 100, 200, "soil"),
    "soil_ph": ("Soil pH", "", 6.0, 7.0, "soil"),
    "water_ph": ("Water pH", "", 6.0, 7.5, "water"),
    "water_ec": ("Water EC", "mS/cm", 0.5, 2.0, "water"),
    "water_nitrate": ("Water nitrate", "mg/L", 5, 50, "water"),
}

# Typical values per zone. Some are set outside the range on purpose
# so the demo shows warnings.
ZONES = {
    "Field A": {"soil_moisture": 35, "nitrogen": 35, "phosphorus": 28, "potassium": 150,
                "soil_ph": 6.5, "water_ph": 6.8, "water_ec": 1.1, "water_nitrate": 20},
    "Field B": {"soil_moisture": 30, "nitrogen": 14, "phosphorus": 25, "potassium": 130,
                "soil_ph": 6.3, "water_ph": 7.0, "water_ec": 1.4, "water_nitrate": 18},
    "Greenhouse": {"soil_moisture": 22, "nitrogen": 40, "phosphorus": 32, "potassium": 170,
                   "soil_ph": 7.4, "water_ph": 6.6, "water_ec": 2.4, "water_nitrate": 35},
}

_NOISE = {"soil_moisture": 1.2, "nitrogen": 0.8, "phosphorus": 0.6, "potassium": 3.0,
          "soil_ph": 0.04, "water_ph": 0.04, "water_ec": 0.05, "water_nitrate": 1.0}


def status_of(metric: str, value: float) -> str:
    _, _, low, high, _ = METRICS[metric]
    return "low" if value < low else "high" if value > high else "ok"


class SensorSimulator:
    def __init__(self, hours: int = 48, seed: int | None = None):
        self.rng = random.Random(seed)
        self.state = {z: dict(v) for z, v in ZONES.items()}
        self.rows: list[dict] = []
        now = datetime.now().replace(minute=0, second=0, microsecond=0)
        for h in range(hours, 0, -1):
            self.step(now - timedelta(hours=h))
        self.step(datetime.now())

    def step(self, when: datetime | None = None) -> None:
        """Take one new reading from every simulated sensor."""
        when = when or datetime.now()
        for zone, base in ZONES.items():
            cur = self.state[zone]
            for m, mean in base.items():
                # drift back toward typical value + random noise
                cur[m] += (mean - cur[m]) * 0.1 + self.rng.gauss(0, _NOISE[m])
                cur[m] = max(0.0, cur[m])
            self.rows.append({"time": when, "zone": zone, **{m: round(v, 2) for m, v in cur.items()}})

    @property
    def history(self) -> pd.DataFrame:
        return pd.DataFrame(self.rows)

    def latest(self) -> pd.DataFrame:
        df = self.history
        return df.sort_values("time").groupby("zone").tail(1).set_index("zone")

    def summary_for_ai(self) -> str:
        lines = []
        for zone, row in self.latest().iterrows():
            parts = []
            for m, (label, unit, low, high, _) in METRICS.items():
                v = row[m]
                parts.append(f"{label} {v:.2f}{unit} [target {low}-{high}, {status_of(m, v)}]")
            lines.append(f"{zone}: " + "; ".join(parts))
        return "\n".join(lines)
