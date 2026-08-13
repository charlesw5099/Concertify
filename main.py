from dotenv import load_dotenv
import os
import base64
from requests import post, get
import json
from flask import Flask, redirect, render_template, request, session
import urllib.parse
import secrets

load_dotenv()

# Use Spotify's ID and Secret tokens, and setlist.fm's API key.
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
SETLISTFM_KEY = os.getenv("SETLISTFM_KEY")
REDIRECT_URI = "http://127.0.0.1:8888/callback"
SCOPE = "user-read-currently-playing playlist-modify-public playlist-modify-private"

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")

@app.route('/')
def home():
    return render_template("index.html", page_title="Home", user_name="Home_Page")


@app.route("/search", methods=['GET', 'POST'])
def search(): 

    if "spotify_access_token" not in session:
        return redirect("/login")

    if request.method == "POST":
        data = request.get_json()
        user_url = data.get("setlistfm_url_field")
        setlistfm_dict = build_setlistfm_dictionary(SETLISTFM_KEY, user_url)
        create_playlist(session["spotify_access_token"], setlistfm_dict)
        return {
            "success": True,
            "message": "Playlist successfully created on Spotify!"
        }
    return render_template("search.html", page_title="Search", user_name="Search_Page")


@app.route("/login")
def login():
    STATE = secrets.token_hex(16) 
    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "scope": SCOPE,
        "redirect_uri": REDIRECT_URI,
        "state": STATE
    }

    auth_url = ("https://accounts.spotify.com/authorize?" + urllib.parse.urlencode(params))
    
    return redirect(auth_url)


@app.route("/callback")
def callback():
    global token

    if request.args.get("state") is not None:
        session["spotify_logged_in"] = True
        CODE = request.args.get("code")
        auth_string = CLIENT_ID + ":" + CLIENT_SECRET
        auth_bytes = auth_string.encode("utf-8")
        auth_base64 = str(base64.b64encode(auth_bytes), "utf-8")

        url = "https://accounts.spotify.com/api/token"
        headers = {
            "Authorization": "Basic " + auth_base64,
            "Content-Type": "application/x-www-form-urlencoded"
        }
        data = {
            "grant_type": "authorization_code",
            "code": CODE,
            "redirect_uri": REDIRECT_URI
        }
        result = post(url, headers=headers, data=data)
        json_result = json.loads(result.content)
        session["spotify_access_token"] = json_result["access_token"]
        token = json_result["access_token"]
        return redirect("http://127.0.0.1:8888/search")
    else:
        return redirect("http://127.0.0.1:8888")


def create_playlist(token, setlistfm_dictionary):
    url = "https://api.spotify.com/v1/me/playlists"
    headers = {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json"
    }
    data = {
        "name": f"{setlistfm_dictionary["artist"]} {setlistfm_dictionary["date"]}",
        "description": f"Setlist for {setlistfm_dictionary["artist"]} playing at {setlistfm_dictionary["venue"]} on {setlistfm_dictionary["date"]}.",
        "public": "false"
    }
    result = post(url, headers=headers, data=json.dumps(data))
    json_result = json.loads(result.content)
    add_songs_url = f"https://api.spotify.com/v1/playlists/{json_result["id"]}/items"

    spotify_uris = get_spotify_uris(token, setlistfm_dictionary)

    addsongs_result = post(add_songs_url, headers=headers, data=json.dumps(spotify_uris))
    newjson_result = json.loads(addsongs_result.content)


def get_auth_header(token):
    return {"Authorization" : "Bearer " + token}


def search_for_song(token, song_name):
    url = "https://api.spotify.com/v1/search"
    headers = get_auth_header(token)
    query = f"?q={song_name}&type=track&limit=1"

    query_url = url + query
    result = get(query_url, headers=headers)
    json_result = json.loads(result.content)
    return json_result["tracks"]["items"][0]


def build_setlistfm_dictionary(setlistfm_key, setlistfm_url):
    # Deconstruct the url to the setlistId
    while setlistfm_url.find('-') != -1:
        setlistfm_url = setlistfm_url[setlistfm_url.find('-') + 1:]
    setlistfm_url = setlistfm_url[:setlistfm_url.find(".html")]

    url = f"https://api.setlist.fm/rest/1.0/setlist/{setlistfm_url}"
    headers = {
        "x-api-key": setlistfm_key,
        "Accept": "application/json"
    }
    result = get(url, headers=headers)
    json_result = json.loads(result.content)

    reconstructed_result = {
        "artist": json_result["artist"]["name"],
        "venue": json_result["venue"]["name"],
        # "tour": json_result["tour"]["name"],
        "date": json_result["eventDate"],
        # Not certain if no name means it's an encore atm?
        "sets": [set["name"][:-1] if "name" in set else "Encore" for set in json_result["sets"]["set"]],
        "songs": [song["name"] for setlist in json_result["sets"]["set"] for song in setlist["song"]]
    }
    return reconstructed_result


def get_spotify_uris(token, setlistfmdict):
    uris = [search_for_song(token, song)["uri"] for song in setlistfmdict["songs"]]
    return uris


if __name__ == "__main__":
    token = 'b'

    app.run(port=8888)
