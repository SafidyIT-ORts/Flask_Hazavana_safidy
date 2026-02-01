# services/ai_model.py
import os
import json
import numpy as np


class DeviceModel:
    """Classifier simple par centroïde (moyenne vectorielle par classe). 
    Avantages : pas de dépendance lourde, très rapide à entraîner/charger."""
    def __init__(self, model_dir="models"):
        self.model_dir = model_dir
        self.centroids_path = os.path.join(model_dir, "centroids.npy")
        self.labels_path = os.path.join(model_dir, "label_map.json")
        self.centroids = None
        self.label_map = None
        if os.path.exists(self.centroids_path) and os.path.exists(self.labels_path):
            self.load()

    def train(self, X, y):
        X = np.asarray(X)
        y = np.asarray(y)
        unique = sorted(list(np.unique(y)))
        # label_map: index (as string) -> label_name
        self.label_map = {str(i): unique[i] for i in range(len(unique))}
        centroids = []
        for lab in unique:
            Xi = X[y == lab]
            centroids.append(np.mean(Xi, axis=0))
        self.centroids = np.vstack(centroids)

    def predict(self, x):
        if self.centroids is None:
            return None, 0.0
        x = np.asarray(x, dtype=float)
        dists = np.linalg.norm(self.centroids - x, axis=1)
        idx = int(np.argmin(dists))
        label = self.label_map[str(idx)]
        confidence = 1.0 / (1.0 + float(dists[idx]))
        return label, confidence

    def save(self):
        os.makedirs(self.model_dir, exist_ok=True)
        np.save(self.centroids_path, self.centroids)
        with open(self.labels_path, "w") as f:
            json.dump(self.label_map, f)

    def load(self):
        self.centroids = np.load(self.centroids_path)
        with open(self.labels_path, "r") as f:
            self.label_map = json.load(f)