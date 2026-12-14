import os
from extensions import db
from models import User, Role, Restaurant, Review, db
from flask import Flask, render_template, request, redirect, url_for, flash, render_template_string, abort 
from extensions import db
from flask_security import Security, SQLAlchemyUserDatastore, auth_required, hash_password, current_user, verify_password, roles_required
from flask_security.utils import logout_user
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

# Flask-Security configuration
app.config["SECURITY_REGISTERABLE"] = True
app.config["SECURITY_CONFIRMABLE"] = False
app.config["SECURITY_SEND_REGISTER_EMAIL"] = False
app.config["SECURITY_RECOVERABLE"] = False
app.config["SECURITY_CHANGEABLE"] = False

# Create database connection object
db.init_app(app)

# Setup Flask-Security
user_datastore = SQLAlchemyUserDatastore(db, User, Role)
security = Security(app, user_datastore)


@app.route('/')
def home():
    return render_template('index.html')

@app.route("/profile")
@auth_required()
def profile():

    user_reviews = Review.query.filter_by(user_id=current_user.id).order_by(Review.created_at.desc()).all()

    return render_template("profile.html", user=current_user, reviews=user_reviews)

@app.route("/profile/edit", methods=["GET", "POST"])
@auth_required()
def edit_profile():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not verify_password(password, current_user.password):
            flash("Incorrect password.", "error")
            return redirect(url_for("edit_profile"))

        if not email or "@" not in email:
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("edit_profile"))

        existing_user = user_datastore.find_user(email=email)

        if existing_user and existing_user.id != current_user.id:
            flash("That email is already registered.", "error")
            return redirect(url_for("edit_profile"))

        current_user.email = email

        db.session.commit()

        flash("Profile updated successfully!", "success")

        return redirect(url_for("profile"))

    return render_template("edit_profile.html", user=current_user)

@app.route("/profile/delete", methods=["GET", "POST"])
@auth_required()
def delete_profile():

    if request.method == "POST":

        password = request.form.get("password", "")

        if not verify_password(password, current_user.password):
            flash("Incorrect password.", "error")
            return redirect(url_for("delete_profile"))

        user = user_datastore.find_user(id=current_user.id)

        for review in list(user.reviews):
            db.session.delete(review)

        logout_user()

        user_datastore.delete_user(user)

        db.session.commit()

        flash("Your account has been deleted.", "success")

        return redirect(url_for("home"))

    return render_template("delete_profile.html")

@app.route("/restaurants")
def restaurants():
    all_restaurants = Restaurant.query.order_by(Restaurant.name.asc()).all()

    return render_template("restaurants.html", restaurants=all_restaurants)

@app.route("/restaurants/add", methods=["GET", "POST"])
@auth_required()
@roles_required("admin")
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

    return render_template("add_restaurants.html")

@app.route("/restaurants/<int:restaurant_id>")
def restaurant_detail(restaurant_id):

    restaurant = Restaurant.query.get_or_404(restaurant_id)

    return render_template("restaurant_detail.html", restaurant=restaurant)

@app.route("/restaurants/<int:restaurant_id>/edit", methods=["GET", "POST"])
@auth_required()
@roles_required("admin")
def edit_restaurant(restaurant_id):

    restaurant = Restaurant.query.get_or_404(restaurant_id)

    if request.method == "POST":

        restaurant.name = request.form.get("name")
        restaurant.address = request.form.get("address")
        restaurant.cuisine = request.form.get("cuisine")
        restaurant.description = request.form.get("description")

        db.session.commit()

        flash("Restaurant updated successfully!", "success")

        return redirect(url_for("restaurant_detail", restaurant_id=restaurant.id))

    return render_template("edit_restaurant.html", restaurant=restaurant)

@app.route("/restaurants/<int:restaurant_id>/delete", methods=["POST"])
@auth_required()
@roles_required("admin")
def delete_restaurant(restaurant_id):

    restaurant = Restaurant.query.get_or_404(restaurant_id)

    db.session.delete(restaurant)
    db.session.commit()

    flash("Restaurant deleted successfully!", "success")

    return redirect(url_for("restaurants"))

@app.route("/restaurants/<int:restaurant_id>/reviews/add",methods=["POST"])
def add_review(restaurant_id):

    restaurant = Restaurant.query.get_or_404(restaurant_id)

    rating = request.form.get("rating", type=int)
    content = request.form.get("content", "").strip()

    if rating is None or rating < 1 or rating > 5:
        flash("Please select a rating between 1 and 5 stars.", "error")

        return redirect(url_for("restaurant_detail", restaurant_id=restaurant.id))

    if not content:
        flash("Please enter a review before submitting.", "error")

        return redirect(url_for("restaurant_detail", restaurant_id=restaurant.id))

    new_review = Review(
        rating=rating,
        content=content,
        user_id=current_user.id,
        restaurant_id=restaurant.id
    )

    db.session.add(new_review)
    db.session.commit()

    flash("Your review was submitted successfully!", "success")

    return redirect(url_for("restaurant_detail", restaurant_id=restaurant.id))

@app.route("/reviews/<int:review_id>/edit", methods=["GET", "POST"])
@auth_required()
def edit_review(review_id):

    review = Review.query.get_or_404(review_id)

    if review.user_id != current_user.id:
        abort(403)

    if request.method == "POST":

        rating = request.form.get("rating", type=int)
        content = request.form.get("content", "").strip()

        if rating is None or rating < 1 or rating > 5:
            flash("Please select a rating between 1 and 5.", "error")

        elif not content:
            flash("Review content cannot be empty.", "error")

        else:
            review.rating = rating
            review.content = content

            db.session.commit()

            flash("Review updated successfully!", "success")

            return redirect(
                url_for("restaurant_detail", restaurant_id=review.restaurant_id))

    return render_template("edit_review.html", review=review)

@app.route("/reviews/<int:review_id>/delete", methods=["POST"])
@auth_required()
def delete_review(review_id):

    review = Review.query.get_or_404(review_id)

    if review.user_id != current_user.id:
        abort(403)

    restaurant_id = review.restaurant_id

    db.session.delete(review)
    db.session.commit()

    flash("Review deleted successfully!", "success")

    return redirect(
        url_for("restaurant_detail", restaurant_id=restaurant_id))

@app.route("/user")
@auth_required()
def user_page():
    return render_template_string("Hello {{ current_user.email }}")

with app.app_context():
    db.create_all()
    if not security.datastore.find_user(email="test@me.com"):
        security.datastore.create_user(email="test@me.com", password=hash_password("password"))
        user_datastore.find_or_create_role(name="admin", description="Restaurant application administrator")
    db.session.commit()
