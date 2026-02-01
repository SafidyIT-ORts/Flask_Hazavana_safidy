from extensions import db

class Pieces(db.Model):
    __tablename__ = 'pieces'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    nbr_appareils = db.Column(db.Integer)
 