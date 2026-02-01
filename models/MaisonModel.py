from database import db

class Maison(db.Model):
    __tablename__ = 'maisons'
    id = db.Column(db.Integer, primary_key=True)
    utilisateur_id = db.Integer(db.String(100), db.ForeignKey('utilisateurs.id'))
    nom = db.Column(db.String(100), nullable=False)
    nbr_pieces = db.Column(db.Integer)
    adresse = db.Column(db.Text)
    