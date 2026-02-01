from extensions import db
from models.PiecesModel import Pieces

class Appareils(db.Model):
    __tablename__ = 'appareils'
    id = db.Column(db.Integer, primary_key=True , autoincrement=True)
    nom = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    puissance = db.Column(db.Integer)
    piece = db.Column(db.String(100))
    etat = db.Column(db.String(100), default=False)
    ampere = db.Column(db.Integer)
    piece_id = db.Column(db.Integer, db.ForeignKey('pieces.id'))
    piece_object = db.relationship("Pieces", backref="appareils")

