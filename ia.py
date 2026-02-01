import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression

def predict_future_consumption(csv_file, appareil_nom, steps_ahead=5):
    """
    Prédit la consommation future (puissance) d'un appareil donné
    à partir des données historiques dans le CSV.
    
    :param csv_file: chemin vers le fichier CSV
    :param appareil_nom: nom de l'appareil à prédire
    :param steps_ahead: nombre de pas de temps à prédire
    :return: liste des prédictions
    """
    # Charger les données
    df = pd.read_csv(csv_file)

    # Filtrer sur l’appareil
    df = df[df['nom'] == appareil_nom].copy()
    if df.empty:
        return {"error": f"Aucun appareil trouvé avec le nom {appareil_nom}"}

    # Créer un index temporel artificiel si non présent
    df['time_index'] = np.arange(len(df))

    # Features : time_index
    X = df[['time_index']]
    y = df['puissance']

    # Modèle simple : régression linéaire
    model = LinearRegression()
    model.fit(X, y)

    # Prédire les prochains steps
    future_index = np.arange(len(df), len(df) + steps_ahead).reshape(-1, 1)
    predictions = model.predict(future_index)

    return {
        "appareil": appareil_nom,
        "historique": y.tolist()[-10:],  # 10 dernières valeurs
        "predictions": predictions.tolist()
    }

def runge_kutta_4_wh(ampere_list, voltage_list, dt_hours=1, n_jours=30):
    """
    Calcule la consommation estimée (Wh) d'un appareil
    via RK4 sur une période donnée.
    
    :param ampere_list: liste des valeurs d'ampérage historique
    :param voltage_list: liste des valeurs de voltage historique
    :param dt_hours: intervalle de temps entre chaque mesure (en heures)
    :param n_jours: nombre de jours à prédire
    :return: consommation estimée totale (Wh)
    """
    # On prend la moyenne des historiques pour simuler
    I_avg = np.mean(ampere_list)
    V_avg = np.mean(voltage_list)

    # On simule Wh sur n_jours * 24h
    total_hours = n_jours * 24
    Wh = 0.0

    for _ in range(int(total_hours / dt_hours)):
        # RK4 pour une équation simple P = V*I
        k1 = V_avg * I_avg
        k2 = V_avg * I_avg
        k3 = V_avg * I_avg
        k4 = V_avg * I_avg
        Wh += (dt_hours / 6.0) * (k1 + 2*k2 + 2*k3 + k4)

    return round(Wh, 2)

def estimate_consumption(csv_file, appareil_nom, jours=30):
    """
    Estime la consommation d’un appareil sur une période (en Wh)
    en utilisant Runge-Kutta 4.
    """
    df = pd.read_csv(csv_file)
    df = df[df["nom"] == appareil_nom]
    if df.empty:
        return {"error": f"Aucun appareil {appareil_nom}"}

    # On suppose que l’appareil a un courant et tension "moyen"
    I = df["ampere"].mean()
    U = df["voltage"].mean()

    # Fonction puissance (constante ici mais généralisable si variation)
    def power(t, y):
        return U * I   # en Watts

    # Intégration avec RK4
    h = 1  # pas = 1h
    n = 24 * jours  # nombre de pas (heures sur 30 jours)
    E = runge_kutta_4_wh(power, 0, 0, h, n)

    return {
        "appareil": appareil_nom,
        "ampere_moy": I,
        "voltage_moy": U,
        "estimation_Wh": round(E, 2),
        "periode_jours": jours
    }


# Exemple d’utilisation directe
if __name__ == "__main__":
    result = predict_future_consumption("data/data.csv", "Frigo", steps_ahead=5)
    print(result)
