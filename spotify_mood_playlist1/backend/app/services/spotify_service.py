import base64
import requests
from datetime import datetime, timedelta
from urllib.parse import urlencode
from fastapi import HTTPException
from ..config import settings


AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
API_BASE_URL = "https://api.spotify.com/v1"

SCOPES = "user-read-recently-played user-top-read playlist-modify-public playlist-modify-private"


def get_auth_url():
    query = {
        "client_id": settings.SPOTIFY_CLIENT_ID,
        "response_type": "code",
        "scope": SCOPES,
        "redirect_uri": settings.SPOTIFY_REDIRECT_URI,
        "show_dialog": "true",
    }
    return f"{AUTH_URL}?{urlencode(query)}"


def exchange_code_for_token(code: str):
    creds = f"{settings.SPOTIFY_CLIENT_ID}:{settings.SPOTIFY_CLIENT_SECRET}"
    b64 = base64.b64encode(creds.encode()).decode()
    headers = {
        "Authorization": f"Basic {b64}",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": settings.SPOTIFY_REDIRECT_URI,
    }
    try:
        r = requests.post(TOKEN_URL, headers=headers, data=data, timeout=20)
        r.raise_for_status()
        payload = r.json()
        payload["expires_at"] = (datetime.utcnow() + timedelta(seconds=payload["expires_in"])).isoformat()
        return payload
    except requests.exceptions.HTTPError as exc:
        text = r.text if "r" in locals() else None
        status = getattr(r, "status_code", 500) if "r" in locals() else 500
        raise HTTPException(status_code=status, detail=f"{status} {exc}: {text}") from exc
    except requests.exceptions.RequestException as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


def _clean_params(params=None):
    if not params:
        return None
    clean = {}
    for k, v in params.items():
        if v is None:
            continue
        if isinstance(v, bool):
            clean[k] = "true" if v else "false"
        else:
            clean[k] = str(v)
    return clean


def spotify_get(url: str, access_token: str, params=None):
    try:
        r = requests.get(
            url,
            headers={"Authorization": f"Bearer {access_token.strip()}"},
            params=_clean_params(params),
            timeout=20,
        )
        r.raise_for_status()
        return r.json()
    except requests.exceptions.HTTPError as exc:
        text = r.text if "r" in locals() else None
        status = getattr(r, "status_code", 500) if "r" in locals() else 500
        raise HTTPException(status_code=status, detail=f"{status} {exc}: {text}") from exc
    except requests.exceptions.RequestException as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


def spotify_post(url: str, access_token: str, json=None):
    try:
        print(f"DEBUG spotify_post: url={url}, json={json}")
        r = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {access_token.strip()}",
                "Content-Type": "application/json",
            },
            json=json,
            timeout=20,
        )
        print(f"DEBUG Response status: {r.status_code}")
        r.raise_for_status()
        result = r.json() if r.text else {}
        print(f"DEBUG Response success: {result}")
        return result
    except requests.exceptions.HTTPError as exc:
        text = r.text if "r" in locals() else None
        status = getattr(r, "status_code", 500) if "r" in locals() else 500
        print(f"DEBUG HTTPError: status={status}, response={text}")
        raise HTTPException(status_code=status, detail=f"{status} {exc}: {text}") from exc
    except requests.exceptions.RequestException as exc:
        print(f"DEBUG RequestException: {exc}")
        raise HTTPException(status_code=502, detail=str(exc)) from exc


def get_me(access_token: str):
    return spotify_get(f"{API_BASE_URL}/me", access_token)


def get_recently_played(access_token: str, limit: int = 30):
    safe_limit = max(1, min(int(limit), 50))
    return spotify_get(
        f"{API_BASE_URL}/me/player/recently-played",
        access_token,
        params={"limit": safe_limit},
    )


def get_top_items(access_token: str, item_type: str, limit: int = 20, time_range: str = "medium_term"):
    safe_limit = max(1, min(int(limit), 50))
    return spotify_get(
        f"{API_BASE_URL}/me/top/{item_type}",
        access_token,
        params={"limit": safe_limit, "time_range": time_range},
    )


def search_tracks(access_token: str, query: str, limit: int = 10):
    safe_limit = max(1, min(int(limit), 10))
    return spotify_get(
        f"{API_BASE_URL}/search",
        access_token,
        params={
            "q": query.strip(),
            "type": "track",
            "limit": safe_limit,
        },
    )


def create_playlist(access_token: str, user_id: str, name: str, description: str):
    return spotify_post(
        f"{API_BASE_URL}/users/{user_id}/playlists",
        access_token,
        {"name": name, "description": description, "public": False},
    )


def create_playlist_for_current_user(access_token: str, name: str, description: str):
    return spotify_post(
        f"{API_BASE_URL}/me/playlists",
        access_token,
        {"name": name, "description": description, "public": False},
    )


def add_items_to_playlist(access_token: str, playlist_id: str, uris: list[str]):
    clean_uris = [u for u in uris if u and isinstance(u, str) and u.startswith("spotify:track:")]
    if not clean_uris:
        raise HTTPException(status_code=400, detail="No valid Spotify track URIs to add")

    print(f"DEBUG add_items_to_playlist: playlist_id={playlist_id}")
    print(f"DEBUG URIs to add: {clean_uris}")
    print(f"DEBUG Payload: {{'uris': {clean_uris}}}")
    
    result = spotify_post(
        f"{API_BASE_URL}/playlists/{playlist_id}/items",
        access_token,
        {"uris": clean_uris},
    )
    print(f"DEBUG add_items result: {result}")
    return result