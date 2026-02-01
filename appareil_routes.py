
from flask import jsonify,Blueprint,request



'''def ajouter_appareil(id,nom, puissance, type_appareil,piece_id):
    with app.app_context():  # ⚡ nécessaire si tu es hors d’une route
        # Créer un objet AppareilModel
        pieces = Pieces.query.get(piece_id)  # cherche l'appareil avec id=1
        if pieces == None:
            ajouter_piece(piece_id)
        appareil = Appareils(id = id,nom=nom, puissance=puissance, type=type_appareil,piece_id=piece_id)
        # Ajouter à la session
        db.session.add(appareil)
        
        # Valider l’insertion
        db.session.commit()
        
        print(f"Appareil '{nom}' ajouté avec succès !")'''

def ajouter_piece(id):
    from app import app
    from extensions import db
    with app.app_context():  # ⚡ nécessaire si tu es hors d’une route
        from models.PiecesModel import Pieces
        
        # Créer un objet AppareilModel
        piece = Pieces(id = id)
        
        # Ajouter à la session
        db.session.add(piece)
        
        # Valider l’insertion
        db.session.commit()
        
        print(f"Piece '{id}' ajouté avec succès !")

'''def recuperer_liste_appareil ():
    with app.app_context():  # ⚡ nécessaire si tu es hors d’une route
        # Créer un objet AppareilModel
        appareils = Appareils.query.all()
    return appareils

def recuperer_liste_piece ():
    with app.app_context():  # ⚡ nécessaire si tu es hors d’une route
        # Créer un objet AppareilModel
        piece = piece.query.all()
    return piece'''
# on crée un blueprint pour les routes "appareils"
appareils_bp = Blueprint('appareils', __name__)

@appareils_bp.route("/devices", methods=["GET"]) 
def get_appareils():
    from models.AppareilModel import Appareils# ton modèle correspondant à la table
    appareils = Appareils.query.all()
    data = [
        {'id': a.id, 'name': a.nom, 'puissance': a.puissance,'ampere' : a.ampere,'chambre' : a.piece_id}
        for a in appareils
    ]
    return jsonify(data)  #  On renvoie du JSON à Flutter

@appareils_bp.route("/devices", methods=["POST"]) 
def add_appareils():
    from models.PiecesModel import Pieces
    from models.AppareilModel import Appareils
    from extensions import db

    data = request.get_json()  # Récupère les données envoyées en JSON

    # Vérifie que toutes les clés nécessaires existent
    required_fields = ["name","puissance","ampere","etat","chambre"]
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Champ '{field}' manquant"}), 400

    # Récupère les valeurs
    #id = data["id"]
    nom = data["name"]
    ampere = data["ampere"]
    puissance = data["puissance"]
    etat = data["etat"]
    #type_appareil = data["type_appareil"]
    piece_id = data["chambre"]

    # Vérifie si la pièce existe
    piece = Pieces.query.get(piece_id)
    if not piece:
        ajouter_piece(piece_id)

    # Crée l'objet Appareils
    appareil = Appareils(
        #id=id,
        nom=nom,
        puissance=puissance,
        etat=etat,
        ampere = ampere,
        #type=type_appareil,
        piece_id=piece_id
    )

    # Ajoute à la base
    db.session.add(appareil)
    db.session.commit()

    return jsonify({"message": f"Appareil '{nom}' ajouté avec succès !"}), 201

@appareils_bp.route("/capteur", methods=["GET"])
def recevoir_valeur():
    valeur = request.args.get("valeur")  # Récupère la valeur envoyée
    if not valeur:
        return jsonify({"error": "Aucune valeur reçue"}), 400
    
    print(f"Valeur reçue depuis l'ESP32 : {valeur}")
    # Tu peux ensuite l’enregistrer dans la base, etc.
    return jsonify({"message": "Valeur bien reçue", "valeur": valeur}), 200

'''if __name__ == "__main__":
    appareils_bp.run(host="0.0.0.0", port=5000)'''

@appareils_bp.route("/detect_appareil", methods=["POST"])
def detect_appareil():
    from models.AppareilModel import Appareils
    from extensions import db
    data = request.get_json()
    puissance_mesuree = data.get("puissance")

    if puissance_mesuree is None:
        return jsonify({"error": "Aucune puissance reçue"}), 400

    # 🔍 Cherche l’appareil le plus proche en puissance
    appareils = Appareils.query.all()
    if not appareils:
        return jsonify({"error": "Aucun appareil enregistré"}), 404

    appareil_trouve = None
    tolerance = 5  # watts de tolérance

    for a in appareils:
        if abs(a.puissance - puissance_mesuree) <= tolerance:
            appareil_trouve = a
            break

    if not appareil_trouve:
        return jsonify({"message": "Aucun appareil correspondant trouvé"}), 200

    # Met à jour l’état de l’appareil
    appareil_trouve.etat = "on"
    db.session.commit()

    print(f"✅ Appareil détecté : {appareil_trouve.nom} ({puissance_mesuree} W)")
    return jsonify({
        "message": f"Appareil détecté : {appareil_trouve.nom}",
        "id": appareil_trouve.id,
        "puissance_attendue": appareil_trouve.puissance,
        "puissance_mesuree": puissance_mesuree
    }), 200

