from typing import Any, Dict, List, Optional
from collections import Counter

from .vector_store import get_similar_tracks


def _safe_track_uri(item: Dict[str, Any]) -> str | None:
    track = item.get("track", {})
    return track.get("uri")


def _safe_track_id(item: Dict[str, Any]) -> str | None:
    track = item.get("track", {})
    return track.get("id")


def _normalize_text(value: str) -> str:
    return (value or "").strip().lower()


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _artist_names(track: Dict[str, Any]) -> List[str]:
    return [
        _normalize_text(a.get("name", ""))
        for a in track.get("artists", [])
        if a.get("name")
    ]


def _build_artist_affinity(top_tracks: List[Dict[str, Any]], top_artists: List[Dict[str, Any]]) -> Counter:
    affinity = Counter()

    for track in top_tracks[:40]:
        for artist in track.get("artists", []):
            name = _normalize_text(artist.get("name", ""))
            if name:
                affinity[name] += 2

    for artist in top_artists[:25]:
        name = _normalize_text(artist.get("name", ""))
        if name:
            affinity[name] += 4

    return affinity


def _build_seed_similarity_map(
    recent_items: List[Dict[str, Any]],
    topn_similar: int = 50,
    recent_seed_limit: int = 2,
) -> Dict[str, float]:
    seed_uris = []
    for item in recent_items[:recent_seed_limit]:
        uri = _safe_track_uri(item)
        if uri:
            seed_uris.append(uri)

    similarity_scores: Dict[str, float] = {}

    for seed_uri in seed_uris:
        try:
            similar_tracks = get_similar_tracks(seed_uri, topn=topn_similar)
            for sim_uri, sim_score in similar_tracks:
                sim_score = float(sim_score)
                if sim_uri not in similarity_scores or sim_score > similarity_scores[sim_uri]:
                    similarity_scores[sim_uri] = sim_score
        except Exception:
            continue

    return similarity_scores


def _compute_taste_centroid(top_track_features_map: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
    if not top_track_features_map:
        return {}

    keys = ["energy", "valence", "tempo", "acousticness", "instrumentalness", "speechiness", "danceability"]
    centroid = {}

    for key in keys:
        vals = []
        for feat in top_track_features_map.values():
            if feat and feat.get(key) is not None:
                vals.append(float(feat[key]))
        if vals:
            centroid[key] = sum(vals) / len(vals)

    return centroid


def _audio_fit_score(
    features: Dict[str, Any],
    centroid: Dict[str, float],
    activity: str,
    mood: str,
) -> float:
    if not features:
        return 0.0

    energy = float(features.get("energy", 0.5) or 0.5)
    valence = float(features.get("valence", 0.5) or 0.5)
    tempo = float(features.get("tempo", 110.0) or 110.0)
    danceability = float(features.get("danceability", 0.5) or 0.5)
    acousticness = float(features.get("acousticness", 0.0) or 0.0)
    instrumentalness = float(features.get("instrumentalness", 0.0) or 0.0)
    speechiness = float(features.get("speechiness", 0.0) or 0.0)

    centroid_energy = centroid.get("energy", 0.5)
    centroid_valence = centroid.get("valence", 0.5)
    centroid_tempo = centroid.get("tempo", 110.0)
    centroid_dance = centroid.get("danceability", 0.5)

    text = f"{activity} {mood}".lower()

    if any(x in text for x in ["study", "focus", "productive", "reading", "coding"]):
        target_energy = 0.36
        target_tempo = 98.0
        target_valence = 0.40
        activity_bonus = (
            0.35 * (1.0 - abs(energy - target_energy))
            + 0.20 * (1.0 - min(abs(tempo - target_tempo) / 40.0, 1.0))
            + 0.10 * instrumentalness
            + 0.05 * (1.0 - speechiness)
        )
    elif any(x in text for x in ["gym", "workout", "run", "party", "dance"]):
        target_energy = 0.82
        target_tempo = 128.0
        target_valence = 0.62
        activity_bonus = (
            0.35 * (1.0 - abs(energy - target_energy))
            + 0.20 * (1.0 - min(abs(tempo - target_tempo) / 45.0, 1.0))
            + 0.08 * danceability
            + 0.05 * (1.0 - acousticness)
        )
    elif any(x in text for x in ["chill", "calm", "relax"]):
        target_energy = 0.30
        target_tempo = 92.0
        target_valence = 0.42
        activity_bonus = (
            0.35 * (1.0 - abs(energy - target_energy))
            + 0.20 * (1.0 - min(abs(tempo - target_tempo) / 35.0, 1.0))
            + 0.08 * acousticness
            + 0.05 * (1.0 - speechiness)
        )
    else:
        target_energy = centroid_energy
        target_tempo = centroid_tempo
        target_valence = centroid_valence
        activity_bonus = 0.0

    centroid_fit = (
        0.32 * (1.0 - abs(energy - centroid_energy))
        + 0.20 * (1.0 - abs(valence - centroid_valence))
        + 0.20 * (1.0 - min(abs(tempo - centroid_tempo) / 40.0, 1.0))
        + 0.12 * (1.0 - abs(danceability - centroid_dance))
    )

    intent_fit = (
        0.28 * (1.0 - abs(energy - target_energy))
        + 0.18 * (1.0 - abs(valence - target_valence))
        + 0.18 * (1.0 - min(abs(tempo - target_tempo) / 45.0, 1.0))
    )

    total = 0.52 * centroid_fit + 0.38 * intent_fit + activity_bonus
    return _clamp(total, 0.0, 1.0)


def score_candidates_with_ml_style(
    recent_items: List[Dict[str, Any]],
    candidates: List[Dict[str, Any]],
    audio_features_map: Optional[Dict[str, Dict[str, Any]]] = None,
    top_tracks: Optional[List[Dict[str, Any]]] = None,
    top_artists: Optional[List[Dict[str, Any]]] = None,
    top_track_features_map: Optional[Dict[str, Dict[str, Any]]] = None,
    activity: str = "",
    mood: str = "",
    user_preferences: Optional[Dict[str, Any]] = None,
    topn_similar: int = 50,
    recent_seed_limit: int = 2,
) -> List[Dict[str, Any]]:
    audio_features_map = audio_features_map or {}
    top_tracks = top_tracks or []
    top_artists = top_artists or []
    top_track_features_map = top_track_features_map or {}
    user_preferences = user_preferences or {}

    seed_similarity_map = _build_seed_similarity_map(
        recent_items=recent_items,
        topn_similar=topn_similar,
        recent_seed_limit=recent_seed_limit,
    )

    artist_affinity = _build_artist_affinity(
        top_tracks=top_tracks,
        top_artists=top_artists,
    )

    taste_centroid = _compute_taste_centroid(top_track_features_map)

    ranked = []

    for candidate in candidates:
        track = candidate.get("track", candidate)
        track_id = track.get("id")
        track_uri = track.get("uri")
        base_score = float(candidate.get("score", 0.0) or 0.0)

        features = audio_features_map.get(track_id, {})
        audio_fit = _audio_fit_score(
            features=features,
            centroid=taste_centroid,
            activity=activity,
            mood=mood,
        )

        sim_score = float(seed_similarity_map.get(track_uri, 0.0) or 0.0)

        artist_names = _artist_names(track)
        if artist_names:
            affinity_raw = max(artist_affinity.get(a, 0) for a in artist_names)
        else:
            affinity_raw = 0
        affinity_score = min(affinity_raw / 12.0, 1.0)

        popularity = float(track.get("popularity", 0) or 0) / 100.0

        pref_artist = 0.0
        if user_preferences:
            primary_artist = artist_names[0] if artist_names else ""
            pref_artist = float(user_preferences.get("artist_affinity", {}).get(primary_artist, 0.0) or 0.0)

        pref_language = float(user_preferences.get("language_affinity", {}).get(candidate.get("language", "unknown"), 0.0) or 0.0)
        pref_energy = float(user_preferences.get("preferred_energy", candidate.get("energy_est", 0.5)) or 0.5)
        energy_alignment = 1.0 - abs(float(candidate.get("energy_est", 0.5) or 0.5) - pref_energy)

        final_score = (
            0.30 * base_score
            + 0.26 * audio_fit
            + 0.16 * sim_score
            + 0.10 * affinity_score
            + 0.06 * popularity
            + 0.06 * _clamp(pref_artist, -1.0, 1.0)
            + 0.03 * _clamp(pref_language, -1.0, 1.0)
            + 0.03 * _clamp(energy_alignment, 0.0, 1.0)
        )

        enriched = {
            **candidate,
            "ml_score": round(final_score, 6),
            "audio_fit_score": round(audio_fit, 6),
            "seed_similarity_score": round(sim_score, 6),
            "artist_affinity_score": round(affinity_score, 6),
        }
        ranked.append(enriched)

    ranked.sort(key=lambda x: x["ml_score"], reverse=True)
    return ranked