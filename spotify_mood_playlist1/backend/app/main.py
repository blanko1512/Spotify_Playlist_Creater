import json
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

from .services.spotify_service import (
    get_auth_url,
    exchange_code_for_token,
    get_recently_played,
    get_top_items,
    search_tracks,
    create_playlist_for_current_user,
    add_items_to_playlist,
)
from .services.recommender import recommend_playlist, generate_playlist_candidates


app = FastAPI(title="Spotify Mood Playlist Builder")
TOKENS = {}


class PlaylistInput(BaseModel):
    access_token: str
    activity: str
    mood: str
    duration_minutes: int


def extract_access_token(access_token: str) -> str:
    token_input = access_token.strip()
    if token_input.startswith("{"):
        try:
            payload = json.loads(token_input)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="Invalid token JSON") from exc

        token_value = payload.get("access_token")
        if not token_value:
            raise HTTPException(status_code=400, detail="Token JSON missing access_token")
        return token_value

    return token_input


@app.get("/")
def root():
    return {"message": "Spotify Mood Playlist Builder running"}


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.get("/auth/login")
def auth_login():
    return {"auth_url": get_auth_url()}


@app.get("/login")
def login():
    return auth_login()


@app.get("/auth/callback")
def auth_callback(code: str):
    token_data = exchange_code_for_token(code)
    return token_data


@app.post("/playlist/generate")
def playlist_generate(payload: PlaylistInput):
    try:
        access_token = extract_access_token(payload.access_token)

        recent = get_recently_played(access_token, 30).get("items", [])
        top_tracks = get_top_items(access_token, "tracks", 20, "medium_term").get("items", [])
        top_artists = get_top_items(access_token, "artists", 10, "medium_term").get("items", [])

        candidates = generate_playlist_candidates(
            search_tracks,
            access_token,
            payload.activity,
            payload.mood,
            top_tracks,
            top_artists,
            "en",
        )

        selected, total_duration = recommend_playlist(
            recent,
            top_tracks,
            top_artists,
            candidates,
            payload.activity,
            payload.mood,
            payload.duration_minutes,
        )

        if len(selected) < 10:
            seen = {t.get("uri") for t in selected}
            for track in candidates:
                uri = track.get("uri")
                if uri and uri not in seen:
                    selected.append(track)
                    seen.add(uri)
                if len(selected) >= 10:
                    break

        if not selected:
            raise HTTPException(status_code=404, detail="No suitable tracks found")

        # Extract and validate URIs
        uris = []
        for t in selected:
            uri = t.get("uri")
            print(f"DEBUG Track: {t.get('name')}, URI: {uri}, Type: {type(uri)}")
            if uri and isinstance(uri, str) and uri.startswith("spotify:track:"):
                uris.append(uri)
        
        print(f"DEBUG Total tracks: {len(selected)}, Valid URIs: {len(uris)}")
        
        if not uris:
            raise HTTPException(status_code=400, detail="No valid track URIs found in selection")
        
        print(f"DEBUG Creating playlist: {payload.activity.title()} x {payload.mood.title()}")
        playlist = create_playlist_for_current_user(
            access_token,
            f"{payload.activity.title()} x {payload.mood.title()}",
            f"Generated for {payload.duration_minutes} minutes",
        )
        print(f"DEBUG Playlist created: {playlist}")
        
        print(f"DEBUG Adding {len(uris)} items to playlist {playlist['id']}")
        add_items_to_playlist(access_token, playlist["id"], uris)
        print(f"DEBUG Items added successfully")

        return {
            "playlist_id": playlist["id"],
            "playlist_url": playlist["external_urls"]["spotify"],
            "tracks_added": len(uris),
            "total_duration_ms": total_duration,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))