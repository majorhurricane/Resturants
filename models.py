from datetime import datetime
from extensions import db
from flask_security.models import fsqla_v3 as fsqla

fsqla.FsModels.set_db_info(db)

class Role(db.Model, fsqla.FsRoleMixin):
    pass

class User(db.Model, fsqla.FsUserMixin):
    reviews = db.relationship("Review", back_populates="user")

class Restaurant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    address = db.Column(db.String(250), nullable=False)
    cuisine = db.Column(db.String(100))
    description = db.Column(db.Text)

    reviews = db.relationship("Review", back_populates="restaurant", cascade="all, delete-orphan")
    @property
    def average_rating(self):
        if not self.reviews:
            return 0

        total = sum(review.rating for review in self.reviews)

        return round(total / len(self.reviews), 1)


    @property
    def review_count(self):
        return len(self.reviews)

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    restaurant_id = db.Column(db.Integer, db.ForeignKey("restaurant.id"), nullable=False)

    user = db.relationship("User", back_populates="reviews")
    restaurant = db.relationship("Restaurant", back_populates="reviews")