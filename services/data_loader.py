# services/data_loader.py
import pandas as pd
import numpy as np

FEATURES = ["current", "voltage", "power", "duration"]

def _ensure_power(df):
# si power absent ou NaN -> le calculer à partir de current * voltage
    if "power" not in df.columns or df["power"].isnull().all():
        if "current" in df.columns and "voltage" in df.columns:
            df["power"] = df["current"].astype(float) * df["voltage"].astype(float)
        else:
            df["power"] = 0.0
    return df




def load_devices_csv(path):
    df = pd.read_csv(path)
    df = _ensure_power(df)
    # renvoyer des types python simples pour JSON
    records = df.to_dict(orient="records")
    return records




def load_training_data(path):
    df = pd.read_csv(path)
    df = _ensure_power(df)
    if "label" not in df.columns:
        return np.empty((0, len(FEATURES))), []
    df = df.dropna(subset=["label"]) # garder que les lignes labellisées
    X = df[FEATURES].astype(float).values
    y = df["label"].astype(str).values
    return X, y