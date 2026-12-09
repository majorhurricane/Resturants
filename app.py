import os
from models import User
from flask import Flask, render_template, request, redirect, url_for, flash, render_template_string
from extensions import db
from flask_security import Security, SQLAlchemyUserDatastore, auth_required, hash_password, current_user
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# Generate a nice key using secrets.token_urlsafe()
app.config['SECRET_KEY'] = os.environ.get("SECRET_KEY", 'c05526e046670f8a046c7511683767b4ff09c3d5feacbe801030a1ec5a6a9472')
# Generate a good salt for password hashing using: secrets.SystemRandom().getrandbits(128)
app.config['SECURITY_PASSWORD_SALT'] = os.environ.get("SECURITY_PASSWORD_SALT", '11516505489412105641651231014616512315')

# have session and remember cookie be samesite (flask/flask_login)
app.config["REMEMBER_COOKIE_SAMESITE"] = "strict"
app.config["SESSION_COOKIE_SAMESITE"] = "strict"

# Use an in-memory db
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///restaurants.db'
# As of Flask-SQLAlchemy 2.4.0 it is easy to pass in options directly to the
# underlying engine. This option makes sure that DB connections from the
# pool are still valid. Important for entire application since
# many DBaaS options automatically close idle connections.
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_pre_ping": True,
}
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Create database connection object
db.init_app(app)

from models import User, Role, Restaurant, Review

# Setup Flask-Security
user_datastore = SQLAlchemyUserDatastore(db, User, Role)
security = Security(app, user_datastore)

@app.route('/')
def home():
    return render_template('index.html')

@app.route("/restaurants")
def restaurants():
    all_restaurants = Restaurant.query.order_by(
        Restaurant.name.asc()
    ).all()

    return render_template(
        "restaurants.html",
        restaurants=all_restaurants
    )

@app.route("/restaurants/add", methods=["GET", "POST"])
def add_restaurant():

    if request.method == "POST":
        name = request.form.get("name")
        address = request.form.get("address")
        cuisine = request.form.get("cuisine")
        description = request.form.get("description")

        new_restaurant = Restaurant(
            name=name,
            address=address,
            cuisine=cuisine,
            description=description
        )

        db.session.add(new_restaurant)
        db.session.commit()

        flash("Restaurant added successfully!", "success")

        return redirect(url_for("restaurants"))

    return render_template("add_restaurant.html")

@app.route("/restaurants/<int:restaurant_id>")
def restaurant_detail(restaurant_id):

    restaurant = Restaurant.query.get_or_404(restaurant_id)

    return render_template(
        "restaurant_detail.html",
        restaurant=restaurant
    )

@app.route("/restaurants/<int:restaurant_id>/edit", methods=["GET", "POST"])
def edit_restaurant(restaurant_id):

    restaurant = Restaurant.query.get_or_404(restaurant_id)

    if request.method == "POST":

        restaurant.name = request.form.get("name")
        restaurant.address = request.form.get("address")
        restaurant.cuisine = request.form.get("cuisine")
        restaurant.description = request.form.get("description")

        db.session.commit()

        flash("Restaurant updated successfully!", "success")

        return redirect(
            url_for(
                "restaurant_detail",
                restaurant_id=restaurant.id
            )
        )

    return render_template(
        "edit_restaurant.html",
        restaurant=restaurant
    )

@app.route("/restaurants/<int:restaurant_id>/delete", methods=["POST"])
def delete_restaurant(restaurant_id):

    restaurant = Restaurant.query.get_or_404(restaurant_id)

    db.session.delete(restaurant)
    db.session.commit()

    flash("Restaurant deleted successfully!", "success")

    return redirect(url_for("restaurants"))

@app.route(
    "/restaurants/<int:restaurant_id>/reviews/add",
    methods=["POST"]
)
@auth_required()
def add_review(restaurant_id):

    restaurant = Restaurant.query.get_or_404(restaurant_id)

    rating = request.form.get("rating", type=int)
    content = request.form.get("content", "").strip()

    # Validate the submitted review
    if rating is None or rating < 1 or rating > 5:
        flash("Please select a rating between 1 and 5 stars.", "error")

        return redirect(
            url_for(
                "restaurant_detail",
                restaurant_id=restaurant.id
            )
        )

    if not content:
        flash("Please enter a review before submitting.", "error")

        return redirect(
            url_for(
                "restaurant_detail",
                restaurant_id=restaurant.id
            )
        )

    # Create the review
    new_review = Review(
        rating=rating,
        content=content,
        user_id=current_user.id,
        restaurant_id=restaurant.id
    )

    db.session.add(new_review)
    db.session.commit()

    flash("Your review was submitted successfully!", "success")

    return redirect(
        url_for(
            "restaurant_detail",
            restaurant_id=restaurant.id
        )
    )

# Views
@app.route("/user")
@auth_required()
def user_page():
    return render_template_string("Hello {{ current_user.email }}")

# one time setup
with app.app_context():
    # Create User to test with
    db.create_all()
    if not security.datastore.find_user(email="test@me.com"):
        security.datastore.create_user(email="test@me.com", password=hash_password("password"))
    db.session.commit()