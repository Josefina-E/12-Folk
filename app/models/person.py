from app.database import db


class Person(db.Model):
    __tablename__ = "persons"

    id = db.Column(db.Integer, primary_key=True)
    personal_id = db.Column(db.String(50), unique=True, nullable=False)
    first_name = db.Column(db.String(100), nullable=False)
    middle_name = db.Column(db.String(100), default="")
    last_name = db.Column(db.String(100), nullable=False)
    occupation = db.Column(db.String(100), default="")
    gender = db.Column(db.String(50), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    place_of_birth = db.Column(db.String(150), nullable=False)

    address_id = db.Column(
        db.Integer,
        db.ForeignKey("addresses.id"),
        nullable=False
    )

    address = db.relationship("Address", backref="persons")

    def to_dict(self):
        return {
            "personal_id": self.personal_id,
            "first_name": self.first_name,
            "middle_name": self.middle_name,
            "last_name": self.last_name,
            "occupation": self.occupation,
            "gender": self.gender,
            "date_of_birth": (
                self.date_of_birth.isoformat()
                if self.date_of_birth else None
            ),
            "place_of_birth": self.place_of_birth,
            "address": self.address.to_dict() if self.address else None
        }