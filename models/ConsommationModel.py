from extensions import db

class Consommation(db.Model):
    __tablename__ = 'consommation'
    id_appareil = db.Column(db.Integer, primary_key=True)
    type_periode = db.Column(db.String(10), primary_key=True)
    periode = db.Column(db.String(20), primary_key=True)
    cons_wh = db.Column(db.Numeric)
    