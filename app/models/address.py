
from app.database import db


class Address(db.Model):
    __tablename__ = "addresses"

    id = db.Column(db.Integer, primary_key=True)
    country = db.Column(db.String(100), nullable=False)
    town = db.Column(db.String(100), nullable=False)
    street = db.Column(db.String(150), nullable=False)
    house_number = db.Column(db.String(20), nullable=False)
    postal_code = db.Column(db.String(20), nullable=False)
    municipality = db.Column(db.String(100), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "country": self.country,
            "town": self.town,
            "street": self.street,
            "house_number": self.house_number,
            "postal_code": self.postal_code,
            "municipality": self.municipality
        }
