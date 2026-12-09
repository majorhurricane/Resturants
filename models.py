
from datetime import datetime

from extensions import db
from flask_security.models import fsqla_v3 as fsqla


# Configure Flask-Security database models
fsqla.FsModels.set_db_info(db)


# User model
class Role(db.Model, fsqla.FsRoleMixin):
    pass


class User(db.Model, fsqla.FsUserMixin):
    reviews = db.relationship("Review", back_populates="user")


# Restaurant model
class Restaurant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    address = db.Column(db.String(250), nullable=False)
    cuisine = db.Column(db.String(100))
    description = db.Column(db.Text)

    reviews = db.relationship(
        "Review",
        back_populates="restaurant",
        cascade="all, delete-orphan"
    )


# Review model
class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    restaurant_id = db.Column(
        db.Integer,
        db.ForeignKey("restaurant.id"),
        nullable=False
    )

    user = db.relationship("User", back_populates="reviews")
    restaurant = db.relationship("Restaurant", back_populates="reviews")
