import sqlite3

from flask import (Flask, abort, g, redirect, render_template,request, url_for)

app = Flask(__name__)
DATABASE = "flashcards.db"

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext 
def close_db(error):
    db = g.pop("db", None)
    if db is not None:
        db.close()
        
def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS decks(
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS cards(
            id ITEGER PRIMARY KEY,
            deck_id INTEGER NOT NULL
            REFERENCES decks(id) ON DELETE CASCADE,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            got INTEGER NOT NULL DEFAULT 0,
           missed INTEGER NOT NULL DEFAULT 0 
        );
        """
    )
    
with app.app_context():
    init_db()
    
@app.route("/")
def index():
    decks = get_db().execute(
        "SELECT * FROM decks ORDER BY name").fetchall()
    return render_template("index.html", decks=decks)

@app.route("/decks", methods=["POST"])
def create_deck():
    name = request.form["name"].strip()
    if name:
        db = get_db()
        db.execute("INSERT INTO decks (name) VALUES (?)", (name,))
        db.commit()
    return redirect(url_for("index")) 