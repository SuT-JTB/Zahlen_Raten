import os
import random
import uuid
from datetime import date

from flask import Flask, redirect, render_template, request, session, url_for
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from score_database import Highscore, engine

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "figma-69")


def get_highscores():
    statement = (
        select(Highscore).order_by(Highscore.versuche, Highscore.Score_id).limit(10)
    )

    with DBSession(engine) as db:
        return db.scalars(statement).all()


def create_score_id(db):
    while True:
        score_id = uuid.uuid4().hex[:10]
        if db.get(Highscore, score_id) is None:
            return score_id


@app.route("/")
def index():
    return render_template("index.html", highscores=get_highscores(), error=None)


@app.route("/start", methods=["POST"])
def start_game():
    player_name = request.form.get("player_name", "").strip()

    if not player_name:
        return (
            render_template(
                "index.html",
                highscores=get_highscores(),
                error="Bitte gib einen Spielernamen ein.",
            ),
            400,
        )

    session["player_name"] = player_name[:50]
    session["number_to_guess"] = random.randint(0, 100)
    session["attempts"] = 0

    return redirect(url_for("game"))


@app.route("/game", methods=["GET", "POST"])
def game():
    if "number_to_guess" not in session:
        return redirect(url_for("index"))

    status = None
    error = None

    if request.method == "POST":
        try:
            guess = int(request.form.get("guess", ""))
        except ValueError:
            error = "Bitte gib eine ganze Zahl zwischen 0 und 100 ein."
        else:
            if not 0 <= guess <= 100:
                error = "Deine Zahl muss zwischen 0 und 100 liegen."
            else:
                session["attempts"] += 1
                number_to_guess = session["number_to_guess"]

                if guess < number_to_guess:
                    status = f"{guess} ist zu klein. Versuch eine größere Zahl ⬆️"
                elif guess > number_to_guess:
                    status = f"{guess} ist zu groß. Versuch eine kleinere Zahl ⬇️"
                else:
                    with DBSession(engine) as db:
                        db.add(
                            Highscore(
                                Score_id=create_score_id(db),
                                name=session["player_name"],
                                versuche=session["attempts"],
                                zeitpunkt=date.today(),
                            )
                        )
                        db.commit()
                    if session["attempts"] == 1:
                        result_message = (
                            f"Wow! {session['player_name']} du hast die Zahl mit nur einem Versuch erraten! \n\n"
                            f"Scheint so als wäre heute dein Glückstag😉"
                        )
                    else:
                        result_message = (
                            f"Glückwunsch, {session['player_name']}! "
                            f"Du hast die Zahl {number_to_guess} in {session['attempts']} "
                            f"Versuchen erraten."
                        )

                    session.pop("number_to_guess", None)
                    session.pop("attempts", None)
                    session.pop("player_name", None)

                    return render_template(
                        "result.html",
                        result_message=result_message,
                        highscores=get_highscores(),
                    )

    return render_template(
        "game.html",
        player_name=session["player_name"],
        status=status,
        error=error,
        highscores=get_highscores(),
    )


@app.route("/new-game")
def new_game():
    session.pop("number_to_guess", None)
    session.pop("attempts", None)
    session.pop("player_name", None)
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
