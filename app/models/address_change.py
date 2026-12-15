from datetime import datetime, timezone

from app.database import db

class AddressChange(db.Model):
    __tablename__ = "address_changes"

    id = db.Column(db.Integer, primary_key=True)

    person_id = db.Column(
        db.Integer,
        db.ForeignKey("persons.id"),
        nullable=False
    )

    old_address_id = db.Column(
        db.Integer,
        db.ForeignKey("addresses.id"),
        nullable=False
    )

    new_address_id = db.Column(
        db.Integer,
        db.ForeignKey("addresses.id"),
        nullable=False
    )

    change_date = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    person = db.relationship("Person", backref="address_changes")

    old_address = db.relationship(
        "Address",
        foreign_keys=[old_address_id]
    )

    new_address = db.relationship(
        "Address",
        foreign_keys=[new_address_id]
    )

    def to_dict(self):
        return {
            "id": self.id,
            "person_id": self.person_id,
            "old_address": self.old_address.to_dict(),
            "new_address": self.new_address.to_dict(),
            "change_date": self.change_date.isoformat()
        }
