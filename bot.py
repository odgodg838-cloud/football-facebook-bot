
import os
import json
import requests
from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

API_KEY = os.environ["API_FOOTBALL_KEY"]
PAGE_ID = os.environ.get("FB_PAGE_ID")
FB_TOKEN = os.environ.get("FB_PAGE_ACCESS_TOKEN")

LEAGUES = {
    39: "Premier League",
    140: "La Liga",
    135: "Serie A",
    78: "Bundesliga",
    61: "Ligue 1"
}

STATE_FILE = "state.json"
TZ = "Africa/Ouagadougou"

def get_fixtures():
    today = datetime.now(ZoneInfo(TZ)).strftime("%Y-%m-%d")
    response = requests.get(
        "https://v3.football.api-sports.io/fixtures",
        headers={"x-apisports-key": API_KEY},
        params={"date": today, "timezone": TZ},
        timeout=30
    )
    response.raise_for_status()
    return response.json()["response"]

def make_image(home, away, score, league, status):
    img = Image.new("RGB", (1080, 1080), "#101827")
    draw = ImageDraw.Draw(img)

    title = "FOOTBALL LIVE"
    draw.text((540, 180), title, fill="white", anchor="mm")
    draw.text((540, 340), league, fill="#36D399", anchor="mm")
    draw.text((540, 510), home, fill="white", anchor="mm")
    draw.text((540, 610), score, fill="#FACC15", anchor="mm")
    draw.text((540, 710), away, fill="white", anchor="mm")
    draw.text((540, 880), status, fill="#36D399", anchor="mm")

    img.save("score.jpg", quality=90)

def publish(home, away, score, league, status):
    if not PAGE_ID or not FB_TOKEN:
        raise RuntimeError("Identifiants Facebook manquants")

    caption = (
        f"⚽ {league}\n\n"
        f"🔥 {home} {score} {away}\n\n"
        f"📊 Statut : {status}\n"
        "#Football #LiveScore #FootballNews"
    )

    make_image(home, away, score, league, status)

    with open("score.jpg", "rb") as photo:
        response = requests.post(
            f"https://graph.facebook.com/v23.0/{PAGE_ID}/photos",
            data={
                "access_token": FB_TOKEN,
                "caption": caption
            },
            files={"source": photo},
            timeout=60
        )

    response.raise_for_status()
    print("Publication réussie :", home, score, away)

def main():
    fixtures = get_fixtures()

    try:
        with open(STATE_FILE, "r") as f:
            state = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        state = {}

    for match in fixtures:
        league_id = match["league"]["id"]
        if league_id not in LEAGUES:
            continue

        fixture = match["fixture"]
        status = fixture["status"]["short"]

        if status in ("NS", "TBD", "PST", "CANC"):
            continue

        home = match["teams"]["home"]["name"]
        away = match["teams"]["away"]["name"]
        goals = match["goals"]
        score = f'{goals["home"]} - {goals["away"]}'
        league = LEAGUES[league_id]
        match_id = str(fixture["id"])

        signature = f'{score}|{status}'

        if state.get(match_id) == signature:
            continue

        publish(home, away, score, league, status)
        state[match_id] = signature

    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

if __name__ == "__main__":
    main()
  
