from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.sql import func

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///recipes.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "dev"  # for flash messages

db = SQLAlchemy(app)

class Recipe(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    minutes = db.Column(db.Integer, nullable=False, default=0)
    is_vegan = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now())

def validate_recipe_form(form):
    """
    Validate recipe form data.
    Returns (name, minutes, is_vegan, has_errors) tuple.
    """
    name = (form.get("name") or "").strip()
    minutes_raw = (form.get("minutes") or "0").strip()
    is_vegan = bool(form.get("is_vegan"))
    
    errors = False
    minutes = 0  # default fallback
    
    if not name:
        flash("Name is required.")
        errors = True
    
    try:
        minutes = int(minutes_raw)
        if minutes < 0:
            flash("Minutes cannot be negative.")
            errors = True
    except ValueError:
        flash("Minutes must be an integer.")
        errors = True
    
    return name, minutes, is_vegan, errors

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        name, minutes, is_vegan, has_errors = validate_recipe_form(request.form)

        if not has_errors:
            try:
                db.session.add(Recipe(name=name, minutes=minutes, is_vegan=is_vegan))
                db.session.commit()
                flash("Recipe created!")
                return redirect(url_for("index"))
            except Exception as e:
                db.session.rollback()
                flash(f"Error saving recipe: {str(e)}")
                app.logger.error(f"Database error: {e}")

    recipes = Recipe.query.order_by(Recipe.created_at.desc()).all()
    return render_template("index.html", recipes=recipes)

@app.route("/update/<int:id>", methods=["GET", "POST"])
def update(id):
    r = Recipe.query.get_or_404(id)
    if request.method == "POST":
        name, minutes, is_vegan, has_errors = validate_recipe_form(request.form)

        if not has_errors:
            try:
                r.name = name
                r.minutes = minutes
                r.is_vegan = is_vegan
                db.session.commit()
                flash("Recipe updated.")
                return redirect(url_for("index"))
            except Exception as e:
                db.session.rollback()
                flash(f"Error updating recipe: {str(e)}")
                app.logger.error(f"Database error: {e}")

    return render_template("edit.html", r=r)

@app.route("/delete/<int:id>", methods=["POST"])
def delete(id):
    r = Recipe.query.get_or_404(id)
    try:
        db.session.delete(r)
        db.session.commit()
        flash("Recipe deleted.")
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting recipe: {str(e)}")
        app.logger.error(f"Database error: {e}")
    return redirect(url_for("index"))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
