import sqlite3
import random

from flask import Flask, abort, g, redirect, render_template, request, url_for, session

app = Flask(__name__)
app.config["SECRET_KEY"] = "dev-only-change-me"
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
            id INTEGER PRIMARY KEY,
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

def get_deck(deck_id):
    deck = get_db().execute(
        "SELECT * FROM decks WHERE id = ?", (deck_id,)).fetchone()
    if deck is None:
        abort(404)
    return deck

@app.route("/decks/<int:deck_id>")
def show_deck(deck_id):
    deck = get_deck(deck_id)
    cards = get_db().execute(
        "SELECT * FROM cards WHERE deck_id = ? ORDER BY id",
        (deck_id,)).fetchall()
    return render_template("deck.html", deck=deck, cards=cards)
   
@app.route("/decks/<int:deck_id>/cards", methods=["POST"])
def create_card(deck_id):
    get_deck(deck_id)
    question = request.form["question"].strip()
    answer = request.form["answer"].strip()
    if question and answer:
        db = get_db()
        db.execute(
            "INSERT INTO cards (deck_id, question, answer) "
            "VALUES (?, ?, ?)", (deck_id, question, answer))
        db.commit()
    return redirect(url_for("show_deck", deck_id=deck_id))

def get_card(card_id):
    card = get_db().execute(
        "SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
    if card is None:
        abort(404)
    return card

@app.route("/cards/<int:card_id>/edit", methods=["GET", "POST"])
def edit_card(card_id):
    card = get_card(card_id)
    if request.method == "POST":
        question = request.form["question"].strip()
        answer = request.form["answer"].strip()
        if question and answer:
            db = get_db()
            db.execute(
                "UPDATE cards SET question = ?, answer = ? "
                "WHERE id = ?", (question, answer, card_id))
            db.commit()
            return redirect(
                url_for("show_deck", deck_id=card["deck_id"])
            )
    return render_template("edit_card.html", card=card)

@app.route("/cards/<int:card_id>/delete", methods=["POST"])
def delete_card(card_id):
    card = get_card(card_id)
    db = get_db()
    db.execute("DELETE FROM cards WHERE id = ?", (card_id,))
    db.commit()
    return redirect(url_for("show_deck", deck_id=card["deck_id"]))

@app.route("/decks/<int:deck_id>/delete", methods=["POST"])
def delete_deck(deck_id):
    get_card(deck_id)
    db = get_db()
    db.execute("DELETE FROM decks WHERE id = ?", (deck_id,))
    db.commit()
    return redirect(url_for("index"))

@app.route("/decks/<int:deck_id>/study/start", methods=["POST"])
def start_study(deck_id):
    get_deck(deck_id)
    rows = get_db().execute(
            "SELECT id FROM cards WHERE deck_id = ?", (deck_id,)).fetchall()
    queue = [row["id"] for row in rows]
    random.shuffle(queue)
    session["deck_id"] = deck_id
    session["queue"] = queue
    return redirect(url_for("study", deck_id=deck_id))

@app.route("/decks/<int:deck_id>/study")
def study(deck_id):
    deck = get_deck(deck_id)
    if session.get("deck_id") != deck_id:
        return redirect(url_for("show_deck", deck_id=deck_id))
    
    queue = session["queue"]
    card = None
    while queue and card is None:
        card = get_db().execute(
            "SELECT * FROM cards WHERE id = ?", (queue[0],)).fetchone()
    if card is None: 
        queue.pop(0)
    session["queue"] = queue
    
    if card is None:
        return render_template("done.html", deck=deck)
    return render_template(
        "study.html", deck=deck, card=card, left=len(queue))

@app.route("/decks/<int:deck_id>/study/next", methods=["POST"])
def next_card(deck_id):
    if session.get("deck_id") == deck_id and session["queue"]:
        session["queue"] = session["queue"][1:]
    return redirect(url_for("study", deck_id=deck_id))
