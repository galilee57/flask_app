from . import bp
from flask import render_template


@bp.get("/")
def home():
    return render_template("index_projet_test.html")