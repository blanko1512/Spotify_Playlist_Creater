from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from .recommender import normalize_text, infer_track_language

_EVENT_STORE: dict[str, list[dict[str, Any]]] = defaultdict(list)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ctx(activity: str, mood: str) -> str:
    return f"{normalize_text(activity)}::{normalize_text(mood)}"


def build_track_profile(track: dict, audio_features: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    artists = [a.get("name", "") for a in track.get("artists", []) if a.get("name")]
    artist = normalize_text(artists[0]) if artists else ""
    text = normalize_text(
        f"{track.get('name', '')} {' '.join(artists)} {track.get('album', {}).get('name', '')}"
    )
    tokens = [w for w in text.split() if len(w) >= 4][:16]

    return {
        "track_id": track.get("id"),
        "artist": artist,
        "language": infer_track_language(track),
        "duration_ms": int(track.get("duration_ms", 0) or 0),
        "energy": float((audio_features or {}).get("energy", 0.5) or 0.5),
        "tempo": float((audio_features or {}).get("tempo", 110.0) or 110.0),
        "valence": float((audio_features or {}).get("valence", 0.5) or 0.5),
        "explicit": bool(track.get("explicit", False)),
        "keywords": tokens,
    }


def compute_feedback_reward(event_type: str, listened_ms: int, duration_ms: int) -> float:
    if duration_ms <= 0:
        return 0.0

    ratio = max(0.0, min(1.0, listened_ms / duration_ms))

    if event_type == "complete":
        return 1.0
    if event_type == "like":
        return 1.4
    if event_type == "skip":
        if ratio < 0.12:
            return -1.0
        if ratio < 0.35:
            return -0.6
        if ratio < 0.70:
            return -0.25
        return -0.05

    if ratio >= 0.85:
        return 0.8
    if ratio >= 0.50:
        return 0.35
    return 0.0


def record_feedback(
    user_id: str,
    activity: str,
    mood: str,
    track: dict,
    listened_ms: int,
    event_type: str,
    audio_features: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    profile = build_track_profile(track, audio_features)

    event = {
        "user_id": user_id,
        "context_key": _ctx(activity, mood),
        "activity": normalize_text(activity),
        "mood": normalize_text(mood),
        "event_type": event_type,
        "listened_ms": int(listened_ms or 0),
        "duration_ms": profile["duration_ms"],
        "reward": compute_feedback_reward(event_type, int(listened_ms or 0), profile["duration_ms"]),
        "track_profile": profile,
        "created_at": utc_now(),
    }

    _EVENT_STORE[user_id].append(event)
    return event


def get_user_context_preferences(user_id: str, activity: str, mood: str) -> dict[str, Any]:
    context_key = _ctx(activity, mood)
    events = [e for e in _EVENT_STORE.get(user_id, []) if e["context_key"] == context_key]

    track_penalty: dict[str, float] = {}
    artist_affinity = defaultdict(float)
    language_affinity = defaultdict(float)
    keyword_affinity = defaultdict(float)

    energy_sum = 0.0
    tempo_sum = 0.0
    valence_sum = 0.0
    count = 0

    for e in events:
        reward = float(e["reward"])
        p = e["track_profile"]

        track_id = p.get("track_id")
        if track_id:
            track_penalty[track_id] = track_penalty.get(track_id, 0.0) + reward

        if p.get("artist"):
            artist_affinity[p["artist"]] += reward * 0.7

        if p.get("language") and p["language"] != "unknown":
            language_affinity[p["language"]] += reward * 0.5

        for token in p.get("keywords", [])[:10]:
            keyword_affinity[token] += reward * 0.15

        energy_sum += reward * float(p.get("energy", 0.5))
        tempo_sum += reward * float(p.get("tempo", 110.0))
        valence_sum += reward * float(p.get("valence", 0.5))
        count += 1

    denom = max(1, count)

    return {
        "track_penalty": track_penalty,
        "artist_affinity": dict(artist_affinity),
        "language_affinity": dict(language_affinity),
        "keyword_affinity": dict(keyword_affinity),
        "preferred_energy": 0.5 if count == 0 else max(0.0, min(1.0, 0.5 + (energy_sum / denom))),
        "preferred_tempo": 110.0 if count == 0 else max(70.0, min(170.0, 110.0 + (tempo_sum / denom))),
        "preferred_valence": 0.5 if count == 0 else max(0.0, min(1.0, 0.5 + (valence_sum / denom))),
        "count": count,
    }