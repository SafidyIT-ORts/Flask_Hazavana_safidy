# app.py
import os
import math
import pandas as pd
from flask_cors import CORS 
from flask import Flask, jsonify, request
from services.data_loader import load_devices_csv, load_training_data
from services.ai_model import DeviceModel
from ia import predict_future_consumption, estimate_consumption
from extensions import db
from appareil_routes import appareils_bp

app = Flask(__name__)
CORS(app)
BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, "data")
MODEL_DIR = os.path.join(BASE_DIR, "models")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)

DATA_CSV = os.path.join(DATA_DIR, "data.csv")
HISTORIQUE_CSV = os.path.join(DATA_DIR, "historique.csv")

model = DeviceModel(model_dir=MODEL_DIR)

'''app = Flask(__name__)'''
# Configuration de la base PostgreSQL
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:MSI-ESIIA@localhost:5432/HAZAVANA'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialise SQLAlchemy avec l’app
db.init_app(app)

app.register_blueprint(appareils_bp)

model = DeviceModel(model_dir=MODEL_DIR)


api_error = None


'''@app.route("/appareils", methods=["GET"]) 
def appareils():
    """Renvoie toutes les lignes du CSV sous forme JSON (liste de dict)."""
    return jsonify()'''
#------------------------------------------------------------------------------------------------------
@app.route("/data", methods=["POST", "GET"]) #donnee es
def live_data():
    if request.method == "POST":
        data = request.get_json() or {}
        try:
            ampere = float(data.get("current", 0.0))
        except:
            ampere = 0.0

        voltage = calcul_voltage(ampere)
        nom = nom_appareil(ampere)

        device_json = {
            "name": nom,
            "ampere": ampere,
            "voltage": voltage,
            "isOn": True,          # par défaut ON si mesure reçue
            "icon": 58826          # codePoint par défaut, tu peux changer
        }

        device_json = clean_nan(device_json)

        save_historique(device_json)
        print("📡 Données reçues :", device_json)
        return jsonify(device_json), 201

    else:  # GET
        appareils = lire_appareils()
        appareils = [clean_nan(a) for a in appareils]
        return jsonify(appareils)
#-----------------------------------------------------------------------------------------------------
def clean_nan(d):
    """Remplace les NaN par 0 ou valeurs par défaut."""
    for k, v in d.items():
        if v is None or (isinstance(v, float) and math.isnan(v)):
            if k in ("ampere", "voltage"):
                d[k] = 0.0
            elif k in ("name", "nom"):
                d[k] = "Unknown"
            elif k == "isOn":
                d[k] = False
            elif k == "icon":
                d[k] = 0
            else:
                d[k] = 0.0
    return d
#-----------------------------------------------------------------------------------------------------   
def save_historique(data):
    """
    Ajoute une ligne de données (dict) dans data.csv et historique.csv.
    """
    df_new = pd.DataFrame([data])
    
    # Append à historique
    if os.path.exists(HISTORIQUE_CSV):
        df_hist = pd.read_csv(HISTORIQUE_CSV)
        df_hist = pd.concat([df_hist, df_new], ignore_index=True)
    else:
        df_hist = df_new
    df_hist.to_csv(HISTORIQUE_CSV, index=False)
    
    # Append à data.csv
    if os.path.exists(DATA_CSV):
        df_data = pd.read_csv(DATA_CSV)
        df_data = pd.concat([df_data, df_new], ignore_index=True)
    else:
        df_data = df_new
    df_data.to_csv(DATA_CSV, index=False)

#-----------------------------------------------------------------------------------------------------
def nom_appareil(ampere):
    # Exemple : map simple ampère -> appareil
    if ampere < 0.1:
        return "Lampe"
    elif ampere < 2:
        return "Frigo"
    elif ampere < 5:
        return "Ventilateur"
    else:
        return "Autre"
#-----------------------------------------------------------------------------------------------------
def calcul_voltage(ampere):
    return 220.0
#-----------------------------------------------------------------------------------------------------
def lire_appareils():
    """Lit le CSV et renvoie une liste de dictionnaires."""
    csv_path = os.path.join(BASE_DIR, "data", "data.csv")
    return load_devices_csv(csv_path)

@app.route("/train", methods=["POST"])
def train():
    """Entraîne le modèle à partir de data/data.csv et sauvegarde le modèle."""
    csv_path = os.path.join(BASE_DIR, "data", "data.csv")
    X, y = load_training_data(csv_path)
    if len(y) == 0:
        return jsonify({"error": "no labeled rows in CSV"}), 400
    model.train(X, y)
    model.save()
    return jsonify({"status": "trained", "n_samples": int(len(y)), "classes": list(model.label_map.values())})

@app.route("/prediction", methods=["GET"])
def prediction():
    appareil_nom = request.args.get("nom", "Frigo")  # Exemple : ?nom=Frigo
    steps = int(request.args.get("steps", 5))
    csv_path = os.path.join(BASE_DIR, "data", "data.csv")  # ✅ correction
    result = predict_future_consumption(csv_path, appareil_nom, steps)
    return jsonify(result)

@app.route("/consommation", methods=["GET"])
def consommation():
    """Estime la consommation d’un appareil sur une période (Wh) avec Runge-Kutta 4"""
    appareil_nom = request.args.get("nom", "Frigo")  # ex: ?nom=Frigo
    jours = int(request.args.get("jours", 30))       # ex: ?jours=30

    csv_path = os.path.join(BASE_DIR, "data", "data.csv")
    result = estimate_consumption(csv_path, appareil_nom, jours)
    return jsonify(result)

@app.route("/consommation-tous", methods=["GET"])
def consommation_tous():
    """Retourne la consommation estimée (Wh) pour tous les appareils sur une période donnée."""
    from ia import runge_kutta_4_wh
    import os
    import pandas as pd

    jours = int(request.args.get("jours", 30))
    csv_path = os.path.join(os.path.dirname(__file__), "data", "data.csv")
    df = pd.read_csv(csv_path)

    appareils_data = []

    for nom_appareil in df["nom"].unique():
        df_app = df[df["nom"] == nom_appareil]
        ampere_list = df_app["ampere"].tolist()
        voltage_list = df_app["voltage"].tolist()
        estimation = runge_kutta_4_wh(ampere_list, voltage_list, n_jours=jours)

        appareils_data.append({
            "nom": nom_appareil,
            "ampere_moy": round(sum(ampere_list)/len(ampere_list), 2),
            "voltage_moy": round(sum(voltage_list)/len(voltage_list), 2),
            "periode_jours": jours,
            "estimation_Wh": estimation
        })

    return jsonify({"appareils": appareils_data})

@app.route("/comparaison-appareils", methods=["GET"])
def comparaison_appareils():
    import pandas as pd

    df = pd.read_csv("data/data.csv")

    comparaison = []
    for appareil_nom, group in df.groupby("nom"):
        # Calcul du plus gourmand
        max_idx = group["puissance"].idxmax()
        plus_gourmand = group.loc[max_idx]

        # Convertir chaque ligne en dict avec types Python natifs
        tous_appareils = []
        for _, row in group.iterrows():
            tous_appareils.append({
                "ampere": float(row["ampere"]),
                "voltage": float(row["voltage"]),
                "puissance": float(row["puissance"]),
            })

        comparaison.append({
            "nom_type": appareil_nom,
            "plus_gourmand": {
                "ampere": float(plus_gourmand["ampere"]),
                "voltage": float(plus_gourmand["voltage"]),
                "puissance": float(plus_gourmand["puissance"]),
            },
            "tous_appareils": tous_appareils
        })

    return jsonify({"comparaison": comparaison})

@app.route("/anomalies", methods=["GET"])
def anomalies():
    csv_path = os.path.join(BASE_DIR, "data", "data.csv")
    appareils = load_devices_csv(csv_path)

    anomalies_list = []
    for app in appareils:
        if float(app.get("puissance", 0)) > 2000:
            anomalies_list.append({
                "nom": app["nom"],
                "type": "puissance élevée",
                "valeur": app["puissance"]
            })
        if float(app.get("ampere", 0)) > 15:
            anomalies_list.append({
                "nom": app["nom"],
                "type": "ampérage trop élevé",
                "valeur": app["ampere"]
            })

    return jsonify({"anomalies": anomalies_list})

@app.route('/chatbot', methods=['POST'])
def chatbot():
    data = request.json
    question = data.get("question", "").lower()
    lang = data.get("lang", "fr")  # langue par défaut: français

    appareils = lire_appareils()  # charge la liste CSV

    # ---- Dictionnaires simples pour explications
    explications = {
        "frigo": {
            "fr": "Le frigo consomme plus car il reste allumé 24h/24 pour garder les aliments au frais.",
            "en": "The fridge consumes more because it runs 24/7 to keep food cold.",
            "mg": "Ny frigo dia mandany be satria mandeha 24 ora isan’andro mba hitazomana ny sakafo mangatsiaka."
        },
        "lampe": {
            "fr": "La lampe consomme peu, surtout si elle est LED.",
            "en": "The lamp consumes little, especially if it's LED.",
            "mg": "Kely ny fandaniana amin'ny jiro, indrindra raha LED izy io."
        },
        "télévision": {
            "fr": "La télévision consomme modérément, surtout lorsqu’elle est allumée longtemps.",
            "en": "The TV consumes moderately, especially when on for a long time.",
            "mg": "Ny fahitalavitra dia mandany antonony, indrindra raha ela no mandeha."
        },
        "ventilateur": {
            "fr": "Le ventilateur consomme peu, mais peut tourner de longues heures.",
            "en": "The fan consumes little but may run for many hours.",
            "mg": "Kely ny fandaniana amin’ny ventilatera fa mety mandeha ora maro."
        }
    }

    # ---- Tarifs électricité (Ariary/kWh)
    tarif_kwh = 800  # ex: 800 Ar / kWh

    # Consommation totale
    if "total" in question:
        total = sum([a["puissance"] for a in appareils])
        facture = (total/1000) * tarif_kwh
        responses = {
            "fr": f"La consommation totale est de {total} W. Cela coûte environ {facture:.2f} Ar.",
            "en": f"Total consumption is {total} W. That costs about {facture:.2f} Ar.",
            "mg": f"Ny fitrohana manontolo dia {total} W. Lany eo ho eo {facture:.2f} Ar izany."
        }
        return jsonify({"response": responses[lang]})

    # Comparaison
    elif "compare" in question or "vs" in question:
        mots = question.split()
        noms = [a["nom"].lower() for a in appareils]
        trouvés = [nom for nom in noms if nom in question]
        if len(trouvés) >= 2:
            a1 = max([a for a in appareils if a["nom"].lower() == trouvés[0]], key=lambda x: x["puissance"])
            a2 = max([a for a in appareils if a["nom"].lower() == trouvés[1]], key=lambda x: x["puissance"])
            if a1["puissance"] > a2["puissance"]:
                gagnant, perdant = a1, a2
            else:
                gagnant, perdant = a2, a1
            responses = {
                "fr": f"{gagnant['nom']} consomme plus ({gagnant['puissance']} W) que {perdant['nom']} ({perdant['puissance']} W).",
                "en": f"{gagnant['nom']} consumes more ({gagnant['puissance']} W) than {perdant['nom']} ({perdant['puissance']} W).",
                "mg": f"{gagnant['nom']} mandany bebe kokoa ({gagnant['puissance']} W) noho {perdant['nom']} ({perdant['puissance']} W)."
            }
            return jsonify({"response": responses[lang]})

    # Explication par appareil
    else:
        for appareil in appareils:
            nom = appareil["nom"].lower()
            if nom in question:
                if nom in explications:
                    return jsonify({"response": explications[nom][lang]})
                else:
                    responses = {
                        "fr": f"{appareil['nom']} consomme {appareil['puissance']} W.",
                        "en": f"{appareil['nom']} consumes {appareil['puissance']} W.",
                        "mg": f"{appareil['nom']} mandany {appareil['puissance']} W."
                    }
                    return jsonify({"response": responses[lang]})

    # Si aucune correspondance
    return jsonify({"response": {
        "fr": "Désolé, je n’ai pas compris la question.",
        "en": "Sorry, I didn’t understand the question.",
        "mg": "Miala tsiny, tsy azoko ny fanontaniana."
    }[lang]})

@app.route("/predict", methods=["POST"])
def predict():
    """Attends un JSON contenant current/voltage/power/duration (au moins power ou current+voltage).
    Retourne prediction + confidence.
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "expecting JSON body"}), 400


    features = {}
    for k in ("current", "voltage", "power", "duration"):
        if k in data:
            try:
                features[k] = float(data[k])
            except Exception:
                features[k] = 0.0


    # compute power if missing
    if "power" not in features and "current" in features and "voltage" in features:
        features["power"] = features["current"] * features["voltage"]


    vec = [
        features.get("current", 0.0),
        features.get("voltage", 0.0),
        features.get("power", 0.0),
        features.get("duration", 0.0),
    ]


    label, conf = model.predict(vec)
    if label is None:
        return jsonify({"error": "model not trained yet"}), 400
    return jsonify({"prediction": label, "confidence": float(conf)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
