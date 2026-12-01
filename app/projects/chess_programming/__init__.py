from flask import Blueprint, render_template

bp = Blueprint("chess_programming", __name__, template_folder="templates")


@bp.get("/")
def home():
    return render_template("index_chess_programming.html")
