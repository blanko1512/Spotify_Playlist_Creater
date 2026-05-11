import re
import math
from collections import Counter
from typing import List, Dict, Tuple, Any, Optional

from .ml_ranker import score_candidates_with_ml_style


HINDI_HINTS = {
    "arijit", "pritam", "shreya", "jubin", "atif", "darshan", "sonu",
    "sunidhi", "rahat", "badshah", "vishal", "shekhar", "anuv",
    "mohit", "sachet", "parampara", "armaan", "amit", "kk", "neha"
}

ENGLISH_HINTS = {
    "taylor", "drake", "weeknd", "billie", "ed", "eminem", "dua",
    "ariana", "justin", "coldplay", "adele", "bruno", "post",
    "selena", "sia", "olivia", "rihanna", "maroon", "imagine"
}

LOW_ENERGY_WORDS = {
    "lofi", "focus", "study", "calm", "soft", "acoustic", "piano",
    "ambient", "instrumental", "chill", "relax", "slow", "dream", "rain"
}

HIGH_ENERGY_WORDS = {
    "party", "dance", "power", "fire", "run", "gym", "workout",
    "boost", "night", "club", "trap", "beat", "hype", "fast"
}

EXPLICIT_PENALTY_ACTIVITIES = {"study", "focus", "deep work", "reading", "productive"}

INTENT_RULES = {
    "study": {
        "positive": {"lofi", "focus", "study", "instrumental", "ambient", "calm", "piano", "soft"},
        "negative": {"party", "dance", "club", "remix", "trap", "hype", "workout", "rage", "drill"},
        "target_energy": 0.34,
        "allow_explicit": False,
    },
    "productive": {
        "positive": {"focus", "ambient", "instrumental", "deep", "work", "coding", "piano", "electronic"},
        "negative": {"breakup", "cry", "club", "party", "romantic", "wedding", "remix"},
        "target_energy": 0.40,
        "allow_explicit": False,
    },
    "focus": {
        "positive": {"focus", "instrumental", "ambient", "calm", "study", "deep", "soft"},
        "negative": {"party", "dance", "club", "rage", "drill", "remix", "hype"},
        "target_energy": 0.35,
        "allow_explicit": False,
    },
    "coding": {
        "positive": {"focus", "electronic", "ambient", "instrumental", "deep", "night", "study"},
        "negative": {"wedding", "romantic", "cry", "party", "club"},
        "target_energy": 0.44,
        "allow_explicit": True,
    },
    "gym": {
        "positive": {"power", "workout", "hype", "run", "boost", "trap", "beat"},
        "negative": {"sleep", "calm", "soft", "acoustic", "piano"},
        "target_energy": 0.82,
        "allow_explicit": True,
    },
    "workout": {
        "positive": {"power", "workout", "hype", "run", "boost", "trap", "beat", "gym"},
        "negative": {"sleep", "calm", "soft", "acoustic", "piano"},
        "target_energy": 0.82,
        "allow_explicit": True,
    },
    "chill": {
        "positive": {"chill", "soft", "calm", "ambient", "night", "slow", "dream"},
        "negative": {"rage", "drill", "hype", "gym", "workout"},
        "target_energy": 0.30,
        "allow_explicit": True,
    },
    "calm": {
        "positive": {"calm", "soft", "ambient", "piano", "slow", "relax"},
        "negative": {"party", "rage", "drill", "hype", "club"},
        "target_energy": 0.28,
        "allow_explicit": False,
    },
}

ABSOLUTE_MIN_POPULARITY = 18
PREFERRED_MIN_POPULARITY = 35


def normalize_text(value: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", (value or "").lower()).strip()


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def parse_intent_tokens(activity: str, mood: str) -> List[str]:
    return normalize_text(f"{activity} {mood}").split()


def infer_track_language(track: dict) -> str:
    artist_names = " ".join(a.get("name", "") for a in track.get("artists", []))
    album_name = track.get("album", {}).get("name", "")
    text = normalize_text(f"{track.get('name', '')} {artist_names} {album_name}")

    hindi_score = sum(1 for w in text.split() if w in HINDI_HINTS)
    english_score = sum(1 for w in text.split() if w in ENGLISH_HINTS)

    if hindi_score > english_score:
        return "hindi"
    if english_score > hindi_score:
        return "english"
    return "unknown"


def detect_user_language_profile(recent_items: list, top_tracks: list) -> Tuple[str, Dict[str, float]]:
    counts = Counter()

    for item in recent_items[:50]:
        track = item.get("track", {})
        if track:
            lang = infer_track_language(track)
            if lang != "unknown":
                counts[lang] += 4

    for track in top_tracks[:30]:
        lang = infer_track_language(track)
        if lang != "unknown":
            counts[lang] += 2

    total = counts["english"] + counts["hindi"]
    if total == 0:
        return "english", {"english": 0.5, "hindi": 0.5}

    english_ratio = counts["english"] / total
    hindi_ratio = counts["hindi"] / total

    if english_ratio >= 0.65:
        return "english", {"english": english_ratio, "hindi": hindi_ratio}
    if hindi_ratio >= 0.65:
        return "hindi", {"english": english_ratio, "hindi": hindi_ratio}
    return "balanced", {"english": english_ratio, "hindi": hindi_ratio}


def infer_genre_anchors(top_artists: list, top_tracks: list, dominant_language: str) -> List[str]:
    text_chunks = []

    for artist in top_artists[:15]:
        genres = artist.get("genres", []) or []
        for g in genres:
            text_chunks.append(normalize_text(g).split())

    flat = []
    for chunk in text_chunks:
        flat.extend(chunk)

    counts = Counter(flat)
    anchors = []

    if dominant_language == "hindi":
        anchors.extend(["bollywood", "hindi", "indian"])
    elif dominant_language == "english":
        anchors.extend(["pop"])

    for token, _ in counts.most_common(8):
        if len(token) >= 4 and token not in anchors:
            anchors.append(token)

    track_names = " ".join(normalize_text(t.get("name", "")) for t in top_tracks[:20])
    if "lofi" in track_names and "lofi" not in anchors:
        anchors.append("lofi")
    if "acoustic" in track_names and "acoustic" not in anchors:
        anchors.append("acoustic")

    return anchors[:6]


def build_queries(
    activity: str,
    mood: str,
    top_artists: list,
    top_tracks: list,
    dominant_language: str,
    genre_anchors: list,
) -> List[str]:
    artist_names = [a.get("name", "") for a in top_artists[:8] if a.get("name")]

    queries = [
        f"{activity} {mood}",
        f"{mood} {activity} songs",
        f"{activity} playlist {mood}",
        f"{activity} {mood} mix",
        f"{activity} songs",
    ]

    if dominant_language == "english":
        queries += [
            f"english {activity} {mood}",
            f"english {mood} songs",
        ]
    elif dominant_language == "hindi":
        queries += [
            f"hindi {activity} {mood}",
            f"bollywood {activity} {mood}",
            f"hindi {mood} songs",
        ]

    for g in genre_anchors[:4]:
        queries.append(f"{g} {activity} {mood}")
        queries.append(f"{g} {activity}")
        queries.append(f"{g} {mood}")

    for name in artist_names[:4]:
        queries.append(f"{name} {mood}")
        queries.append(f"{name} {activity}")

    for track in top_tracks[:5]:
        name = track.get("name")
        if name:
            queries.append(f"{name} {mood}")

    return list(dict.fromkeys(q.strip() for q in queries if q.strip()))


def track_to_text(track: dict, activity: str = "", mood: str = "") -> str:
    artist_names = " ".join(a.get("name", "") for a in track.get("artists", []))
    album_name = track.get("album", {}).get("name", "")
    name = track.get("name", "")
    return normalize_text(f"{name} {artist_names} {album_name} {activity} {mood}")


def generate_playlist_candidates(
    spotify_client,
    access_token: str,
    activity: str,
    mood: str,
    top_tracks: list,
    top_artists: list,
    dominant_language: str,
) -> List[dict]:
    genre_anchors = infer_genre_anchors(top_artists, top_tracks, dominant_language)
    queries = build_queries(activity, mood, top_artists, top_tracks, dominant_language, genre_anchors)
    candidates = {}

    for q in queries:
        results = spotify_client(access_token, q, 12)
        for item in results.get("tracks", {}).get("items", []):
            track_id = item.get("id")
            if track_id:
                candidates[track_id] = item

    return list(candidates.values())


def get_session_mode(activity: str, mood: str) -> str:
    text = normalize_text(f"{activity} {mood}")
    if any(x in text for x in ["study", "focus", "productive", "deep work", "reading", "coding"]):
        return "background"
    if any(x in text for x in ["gym", "workout", "run", "party", "dance", "drive"]):
        return "active"
    return "mixed"


def estimate_energy(track: dict, activity: str, mood: str, features: Optional[Dict[str, Any]] = None) -> float:
    if features and features.get("energy") is not None:
        return float(features["energy"])

    popularity = (track.get("popularity", 0) or 0) / 100.0
    text = track_to_text(track, activity, mood)

    high = sum(1 for w in text.split() if w in HIGH_ENERGY_WORDS)
    low = sum(1 for w in text.split() if w in LOW_ENERGY_WORDS)

    duration_min = (track.get("duration_ms", 0) or 0) / 60000.0
    duration_bonus = 0.04 if 2.2 <= duration_min <= 4.8 else 0.0

    score = 0.45 + (0.16 * popularity) + (0.07 * high) - (0.07 * low) + duration_bonus
    return clamp(score, 0.0, 1.0)


def _get_tempo(track: dict, features: Optional[Dict[str, Any]] = None) -> float:
    if features and features.get("tempo") is not None:
        return float(features["tempo"])

    duration_min = (track.get("duration_ms", 0) or 0) / 60000.0
    pop = (track.get("popularity", 0) or 0) / 100.0
    est = 95.0 + (22.0 * pop)
    if duration_min < 2.5:
        est += 6.0
    if duration_min > 5.0:
        est -= 5.0
    return clamp(est, 70.0, 170.0)


def target_curve(activity: str, mood: str, n: int) -> List[float]:
    text = normalize_text(f"{activity} {mood}")

    if any(x in text for x in ["study", "focus", "productive", "deep work", "reading", "coding"]):
        base = [0.30, 0.32, 0.34, 0.35, 0.36, 0.36, 0.35, 0.34, 0.33, 0.32, 0.31, 0.30]
    elif any(x in text for x in ["workout", "gym", "run", "cardio", "party", "dance"]):
        base = [0.56, 0.63, 0.71, 0.79, 0.84, 0.88, 0.90, 0.87, 0.81, 0.73, 0.64, 0.56]
    elif any(x in text for x in ["chill", "relax", "calm"]):
        base = [0.24, 0.26, 0.28, 0.30, 0.31, 0.32, 0.31, 0.30, 0.29, 0.28, 0.27, 0.25]
    else:
        base = [0.38, 0.42, 0.46, 0.50, 0.54, 0.56, 0.55, 0.52, 0.49, 0.45, 0.42, 0.39]

    if n <= len(base):
        return base[:n]
    return [base[min(int(i * len(base) / n), len(base) - 1)] for i in range(n)]


def get_active_intent_profiles(activity: str, mood: str) -> List[dict]:
    tokens = parse_intent_tokens(activity, mood)
    text = normalize_text(f"{activity} {mood}")
    matched = []

    for key, rule in INTENT_RULES.items():
        if key in tokens or key in text:
            matched.append(rule)

    if not matched:
        matched.append({
            "positive": set(tokens),
            "negative": set(),
            "target_energy": 0.50,
            "allow_explicit": True,
        })

    return matched


def activity_mood_bonus(track: dict, activity: str, mood: str) -> float:
    text = track_to_text(track, activity, mood)
    words = set(text.split())
    activity_n = normalize_text(activity)
    mood_n = normalize_text(mood)

    bonus = 0.0
    if any(k in words for k in LOW_ENERGY_WORDS) and (
        "study" in activity_n or "focus" in activity_n or "calm" in mood_n or "productive" in mood_n
    ):
        bonus += 0.08

    if any(k in words for k in HIGH_ENERGY_WORDS) and (
        "workout" in activity_n or "gym" in activity_n or "energetic" in mood_n or "aggressive" in mood_n
    ):
        bonus += 0.08

    return bonus


def explicit_penalty(track: dict, activity: str) -> float:
    a = normalize_text(activity)
    if track.get("explicit") and any(key in a for key in EXPLICIT_PENALTY_ACTIVITIES):
        return -0.10
    return 0.0


def build_artist_memory(recent_items: list, top_tracks: list, top_artists: list) -> Counter:
    artist_counter = Counter()

    for item in recent_items[:40]:
        track = item.get("track", {})
        for artist in track.get("artists", []):
            name = normalize_text(artist.get("name", ""))
            if name:
                artist_counter[name] += 4

    for track in top_tracks[:35]:
        for artist in track.get("artists", []):
            name = normalize_text(artist.get("name", ""))
            if name:
                artist_counter[name] += 2

    for artist in top_artists[:20]:
        name = normalize_text(artist.get("name", ""))
        if name:
            artist_counter[name] += 5

    return artist_counter


def familiarity_score(track: dict, artist_memory: Counter) -> float:
    artists = [normalize_text(a.get("name", "")) for a in track.get("artists", [])]
    if not artists:
        return 0.0
    raw = max(artist_memory.get(a, 0) for a in artists)
    return min(raw / 12.0, 1.0)


def novelty_label(track: dict, artist_memory: Counter) -> str:
    fam = familiarity_score(track, artist_memory)
    if fam >= 0.72:
        return "familiar"
    if fam <= 0.16:
        return "discovery"
    return "adjacent"


def desired_discovery_ratio(session_mode: str) -> float:
    if session_mode == "background":
        return 0.14
    if session_mode == "active":
        return 0.26
    return 0.18


def transition_similarity(
    track_a: dict,
    track_b: dict,
    features_a: Optional[Dict[str, Any]] = None,
    features_b: Optional[Dict[str, Any]] = None,
) -> float:
    text_a = set(track_to_text(track_a).split())
    text_b = set(track_to_text(track_b).split())

    jaccard = 0.0
    if text_a and text_b:
        jaccard = len(text_a & text_b) / max(1, len(text_a | text_b))

    artist_a = {normalize_text(a.get("name", "")) for a in track_a.get("artists", []) if a.get("name")}
    artist_b = {normalize_text(a.get("name", "")) for a in track_b.get("artists", []) if a.get("name")}
    artist_overlap = 1.0 if artist_a & artist_b else 0.0

    dur_a = (track_a.get("duration_ms", 0) or 0) / 60000.0
    dur_b = (track_b.get("duration_ms", 0) or 0) / 60000.0
    dur_penalty = min(abs(dur_a - dur_b) / 5.0, 1.0)

    energy_a = estimate_energy(track_a, "", "", features_a)
    energy_b = estimate_energy(track_b, "", "", features_b)
    energy_fit = 1.0 - abs(energy_a - energy_b)

    tempo_a = _get_tempo(track_a, features_a)
    tempo_b = _get_tempo(track_b, features_b)
    tempo_diff = abs(tempo_a - tempo_b)
    tempo_fit = clamp(1.0 - (tempo_diff / 28.0), 0.0, 1.0)

    return clamp(
        0.28 * jaccard
        + 0.16 * artist_overlap
        + 0.30 * energy_fit
        + 0.24 * tempo_fit
        - 0.10 * dur_penalty,
        0.0,
        1.0,
    )


def intent_relevance_score(
    track: dict,
    activity: str,
    mood: str,
    energy_est: float,
    features: Optional[Dict[str, Any]] = None,
) -> float:
    text = set(track_to_text(track, activity, mood).split())
    profiles = get_active_intent_profiles(activity, mood)
    scores = []

    tempo = _get_tempo(track, features)
    valence = float(features.get("valence", 0.5)) if features else 0.5
    combined_intent = normalize_text(activity + " " + mood)

    for profile in profiles:
        pos_hits = sum(1 for w in text if w in profile["positive"])
        neg_hits = sum(1 for w in text if w in profile["negative"])

        keyword_score = (0.12 * pos_hits) - (0.16 * neg_hits)
        energy_fit = 1.0 - abs(energy_est - profile["target_energy"])
        energy_score = 0.42 * energy_fit

        tempo_score = 0.0
        if profile["target_energy"] >= 0.70:
            tempo_score = 0.14 * clamp((tempo - 105.0) / 35.0, 0.0, 1.0)
        elif profile["target_energy"] <= 0.36:
            tempo_score = 0.14 * clamp((125.0 - tempo) / 45.0, 0.0, 1.0)

        valence_score = 0.0
        if "chill" in combined_intent or "calm" in combined_intent:
            valence_score = 0.08 * (1.0 - abs(valence - 0.38))
        elif "gym" in combined_intent or "workout" in combined_intent:
            valence_score = 0.08 * (1.0 - abs(valence - 0.62))

        explicit_score = 0.0
        if not profile["allow_explicit"] and track.get("explicit"):
            explicit_score -= 0.18

        base = 0.28 + keyword_score + energy_score + tempo_score + valence_score + explicit_score
        scores.append(base)

    return clamp(max(scores), 0.0, 1.0)


def language_match_bonus(track_language: str, dominant_language: str, lang_distribution: Dict[str, float]) -> float:
    if track_language == "unknown":
        return 0.0
    if dominant_language == "balanced":
        return 0.03
    if track_language == dominant_language:
        return 0.10

    dominant_ratio = max(lang_distribution.get("english", 0.5), lang_distribution.get("hindi", 0.5))
    if dominant_ratio >= 0.80:
        return -0.16
    return -0.06


def soft_popularity_score(track: dict, artist_memory: Counter, session_mode: str) -> float:
    pop = track.get("popularity", 0) or 0
    fam = familiarity_score(track, artist_memory)

    if pop < ABSOLUTE_MIN_POPULARITY and fam < 0.55:
        return -0.22
    if pop < PREFERRED_MIN_POPULARITY and fam < 0.35:
        return -0.08

    if session_mode == "background":
        if 35 <= pop <= 75:
            return 0.06
        if pop > 90:
            return -0.04
    else:
        if 45 <= pop <= 88:
            return 0.06
        if pop > 92:
            return 0.02

    return 0.0


def artist_repeat_penalty(artist: str, artist_counts: Counter) -> float:
    if artist_counts[artist] >= 2:
        return 1.2
    if artist_counts[artist] == 1:
        return 0.18
    return 0.0


def style_repeat_penalty(item: Dict, recent_picks: List[Dict]) -> float:
    if not recent_picks:
        return 0.0

    penalty = 0.0
    for prev in recent_picks[-3:]:
        same_lang = item.get("language", "unknown") != "unknown" and item.get("language") == prev.get("language")
        same_novelty = item.get("novelty") == prev.get("novelty")
        close_energy = abs(item.get("energy_est", 0.0) - prev.get("energy_est", 0.0)) < 0.05
        if same_lang and same_novelty and close_energy:
            penalty += 0.05

    return min(penalty, 0.14)


def familiarity_target_score(fam: float, session_mode: str) -> float:
    if session_mode == "background":
        target = 0.70
    elif session_mode == "active":
        target = 0.52
    else:
        target = 0.60
    return 1.0 - abs(fam - target)


def estimate_required_track_count(duration_minutes: int) -> int:
    avg_track_minutes = 3.6
    return max(12, min(50, math.ceil(duration_minutes / avg_track_minutes) + 3))


def _compute_taste_centroid(top_track_features_map: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
    if not top_track_features_map:
        return {}

    keys = ["energy", "valence", "tempo", "acousticness", "instrumentalness", "speechiness"]
    out = {}
    for key in keys:
        vals = []
        for feat in top_track_features_map.values():
            if feat and feat.get(key) is not None:
                vals.append(float(feat[key]))
        if vals:
            out[key] = sum(vals) / len(vals)
    return out


def _discovery_bonus(track: dict, artist_memory: Counter, session_mode: str) -> float:
    novelty = novelty_label(track, artist_memory)
    if session_mode == "background":
        if novelty == "adjacent":
            return 0.05
        if novelty == "discovery":
            return -0.02
        return 0.03
    if session_mode == "active":
        if novelty == "adjacent":
            return 0.06
        if novelty == "discovery":
            return 0.04
        return 0.01
    if novelty == "adjacent":
        return 0.06
    if novelty == "discovery":
        return 0.02
    return 0.02


def _get_heuristic_scores(
    recent_items: list,
    top_tracks: list,
    top_artists: list,
    candidates: list,
    activity: str,
    mood: str,
    audio_features_map: Optional[Dict[str, Dict[str, Any]]] = None,
    top_track_features_map: Optional[Dict[str, Dict[str, Any]]] = None,
    user_preferences: Optional[Dict[str, Any]] = None,
) -> List[Dict]:
    audio_features_map = audio_features_map or {}
    top_track_features_map = top_track_features_map or {}
    user_preferences = user_preferences or {}

    artist_memory = build_artist_memory(recent_items, top_tracks, top_artists)
    session_mode = get_session_mode(activity, mood)
    dominant_language, lang_distribution = detect_user_language_profile(recent_items, top_tracks)
    taste_centroid = _compute_taste_centroid(top_track_features_map)

    scored_items = []

    for track in candidates:
        tid = track.get("id")
        features = audio_features_map.get(tid, {})
        energy_est = float(features.get("energy", estimate_energy(track, activity, mood)))
        intent_score = intent_relevance_score(track, activity, mood, energy_est, features)
        if intent_score < 0.18:
            continue

        mood_bonus = activity_mood_bonus(track, activity, mood)
        exp_penalty = explicit_penalty(track, activity)
        pop_bonus = soft_popularity_score(track, artist_memory, session_mode)
        fam = familiarity_score(track, artist_memory)
        fam_target = familiarity_target_score(fam, session_mode)
        track_language = infer_track_language(track)
        lang_bonus = language_match_bonus(track_language, dominant_language, lang_distribution)
        novelty = novelty_label(track, artist_memory)
        artist_names = [a.get("name", "") for a in track.get("artists", []) if a.get("name")]
        primary_artist = normalize_text(artist_names[0]) if artist_names else ""
        discovery_bonus = _discovery_bonus(track, artist_memory, session_mode)

        track_penalty = user_preferences.get("track_penalty", {}).get(tid, 0.0)
        artist_pref = user_preferences.get("artist_affinity", {}).get(primary_artist, 0.0)
        language_pref = user_preferences.get("language_affinity", {}).get(track_language, 0.0)

        keyword_pref = 0.0
        user_kw = user_preferences.get("keyword_affinity", {})
        for token in track_to_text(track, activity, mood).split()[:12]:
            keyword_pref += user_kw.get(token, 0.0)
        keyword_pref = clamp(keyword_pref, -0.25, 0.25)

        pref_energy = float(user_preferences.get("preferred_energy", energy_est))
        energy_alignment = 1.0 - abs(energy_est - pref_energy)

        taste_fit = 0.0
        if features and taste_centroid:
            energy_fit = 1.0 - abs(float(features.get("energy", energy_est)) - taste_centroid.get("energy", energy_est))
            tempo_fit = 1.0 - min(abs(float(features.get("tempo", 110.0)) - taste_centroid.get("tempo", 110.0)) / 35.0, 1.0)
            valence_fit = 1.0 - abs(float(features.get("valence", 0.5)) - taste_centroid.get("valence", 0.5))
            taste_fit = clamp((0.45 * energy_fit) + (0.30 * tempo_fit) + (0.25 * valence_fit), 0.0, 1.0)

        score = (
            0.28 * intent_score
            + 0.10 * fam_target
            + 0.06 * fam
            + 0.07 * pop_bonus
            + 0.10 * mood_bonus
            + 0.05 * lang_bonus
            + 0.14 * taste_fit
            + 0.10 * discovery_bonus
            + 0.16 * clamp(track_penalty, -1.0, 1.0)
            + 0.10 * clamp(artist_pref, -1.0, 1.0)
            + 0.05 * clamp(language_pref, -1.0, 1.0)
            + 0.08 * keyword_pref
            + 0.08 * energy_alignment
        )

        if exp_penalty < 0:
            score += exp_penalty

        scored_items.append({
            "track": track,
            "score": clamp(score, 0.0, 1.0),
            "intent_score": intent_score,
            "familiarity": fam,
            "energy_est": energy_est,
            "tempo_est": _get_tempo(track, features),
            "language": track_language,
            "novelty": novelty,
            "primary_artist": primary_artist,
            "taste_fit": taste_fit,
        })

    scored_items.sort(
        key=lambda x: (
            x["score"],
            x["intent_score"],
            x.get("taste_fit", 0.0),
            x["familiarity"],
        ),
        reverse=True,
    )
    return scored_items


def score_candidates(
    recent_items: list,
    top_tracks: list,
    top_artists: list,
    candidates: list,
    activity: str,
    mood: str,
    duration_minutes: int,
    audio_features_map: Optional[Dict[str, Dict[str, Any]]] = None,
    top_track_features_map: Optional[Dict[str, Dict[str, Any]]] = None,
    user_preferences: Optional[Dict[str, Any]] = None,
) -> List[Dict]:
    if not candidates:
        return []

    audio_features_map = audio_features_map or {}
    top_track_features_map = top_track_features_map or {}
    user_preferences = user_preferences or {}

    heuristic_scored = _get_heuristic_scores(
        recent_items=recent_items,
        top_tracks=top_tracks,
        top_artists=top_artists,
        candidates=candidates,
        activity=activity,
        mood=mood,
        audio_features_map=audio_features_map,
        top_track_features_map=top_track_features_map,
        user_preferences=user_preferences,
    )

    if not heuristic_scored:
        return []

    ml_scored = score_candidates_with_ml_style(
        recent_items=recent_items,
        candidates=heuristic_scored,
        audio_features_map=audio_features_map,
        top_tracks=top_tracks,
        top_artists=top_artists,
        top_track_features_map=top_track_features_map,
        activity=activity,
        mood=mood,
        user_preferences=user_preferences,
    )

    ml_score_map = {}
    ml_components = {}
    for item in ml_scored:
        track = item.get("track", {})
        track_id = track.get("id")
        if track_id:
            ml_score_map[track_id] = item.get("ml_score", 0.0)
            ml_components[track_id] = {
                "audio_fit_score": item.get("audio_fit_score", 0.0),
                "seed_similarity_score": item.get("seed_similarity_score", 0.0),
                "artist_affinity_score": item.get("artist_affinity_score", 0.0),
            }

    final_scored = []
    for item in heuristic_scored:
        track = item.get("track", {})
        track_id = track.get("id")
        ml_score = ml_score_map.get(track_id, 0.0)

        item["ml_score"] = ml_score
        item.update(ml_components.get(track_id, {}))
        item["score"] = clamp((0.48 * item["score"]) + (0.52 * ml_score), 0.0, 1.5)
        final_scored.append(item)

    final_scored.sort(
        key=lambda x: (
            x["score"],
            x.get("ml_score", 0.0),
            x.get("intent_score", 0.0),
            x.get("audio_fit_score", 0.0),
        ),
        reverse=True,
    )
    return final_scored


def _tempo_window(activity: str, mood: str) -> Tuple[float, float]:
    text = normalize_text(f"{activity} {mood}")
    if any(x in text for x in ["gym", "workout", "run", "party", "dance"]):
        return 108.0, 165.0
    if any(x in text for x in ["study", "focus", "calm", "chill", "productive", "reading"]):
        return 68.0, 122.0
    return 78.0, 145.0


def _novelty_target_pattern(session_mode: str, desired_count: int) -> List[str]:
    pattern = []
    if session_mode == "background":
        base = ["familiar", "adjacent", "familiar", "adjacent", "familiar", "discovery"]
    elif session_mode == "active":
        base = ["familiar", "adjacent", "discovery", "adjacent", "familiar", "adjacent"]
    else:
        base = ["familiar", "adjacent", "familiar", "discovery", "adjacent", "familiar"]

    while len(pattern) < desired_count:
        pattern.extend(base)
    return pattern[:desired_count]


def sequence_tracks(
    scored_tracks: List[Dict],
    activity: str,
    mood: str,
    desired_count: int,
    audio_features_map: Optional[Dict[str, Dict[str, Any]]] = None,
) -> List[dict]:
    if not scored_tracks:
        return []

    audio_features_map = audio_features_map or {}
    session_mode = get_session_mode(activity, mood)
    discovery_ratio = desired_discovery_ratio(session_mode)
    max_discovery = max(1, round(desired_count * discovery_ratio))
    pool = scored_tracks[:max(desired_count * 8, 120)]
    curve = target_curve(activity, mood, min(desired_count, len(pool)))
    min_tempo, max_tempo = _tempo_window(activity, mood)
    novelty_pattern = _novelty_target_pattern(session_mode, desired_count)

    remaining = pool[:]
    ordered = []
    ordered_meta = []
    artist_counts = Counter()
    novelty_counts = Counter()
    language_counts = Counter()

    prev_track = None
    prev_energy = None
    prev_tempo = None

    for idx, target in enumerate(curve):
        best_idx = None
        best_total = -10**9
        current_playlist_lang = language_counts.most_common(1)[0][0] if language_counts else None
        expected_novelty = novelty_pattern[idx] if idx < len(novelty_pattern) else "adjacent"

        for i, item in enumerate(remaining):
            track = item["track"]
            track_id = track.get("id")
            features = audio_features_map.get(track_id, {})
            artist = item.get("primary_artist", "")
            novelty = item.get("novelty", "adjacent")
            relevance = item.get("score", 0.0)
            energy = estimate_energy(track, activity, mood, features)
            tempo = _get_tempo(track, features)
            intent_score = item.get("intent_score", 0.0)
            language = item.get("language", "unknown")

            if artist and artist_counts[artist] >= 2:
                continue
            if novelty == "discovery" and novelty_counts["discovery"] >= max_discovery:
                continue
            if tempo < min_tempo or tempo > max_tempo:
                continue

            language_penalty = 0.0
            if current_playlist_lang and language != "unknown" and language != current_playlist_lang:
                language_penalty = 0.08

            curve_fit = 1.0 - abs(energy - target)
            jump_penalty = 0.0 if prev_energy is None else 0.24 * abs(energy - prev_energy)

            tempo_jump_penalty = 0.0
            if prev_tempo is not None:
                tempo_diff = abs(tempo - prev_tempo)
                if tempo_diff > 22:
                    tempo_jump_penalty = 0.28
                elif tempo_diff > 14:
                    tempo_jump_penalty = 0.14

            transition_fit = 0.0
            if prev_track is not None:
                prev_id = prev_track.get("id")
                prev_features = audio_features_map.get(prev_id, {})
                transition_fit = transition_similarity(prev_track, track, prev_features, features)

            repeat_penalty = artist_repeat_penalty(artist, artist_counts) if artist else 0.0
            style_penalty = style_repeat_penalty(item, ordered_meta)

            novelty_fit = 0.0
            if novelty == expected_novelty:
                novelty_fit += 0.10
            elif expected_novelty == "familiar" and novelty == "adjacent":
                novelty_fit += 0.04
            elif expected_novelty == "adjacent" and novelty == "familiar":
                novelty_fit += 0.02
            elif expected_novelty == "discovery" and novelty == "adjacent":
                novelty_fit += 0.04
            elif expected_novelty == "discovery" and novelty == "familiar":
                novelty_fit -= 0.03

            familiar_cap_penalty = 0.0
            if novelty == "familiar" and novelty_counts["familiar"] > int(desired_count * 0.55):
                familiar_cap_penalty = 0.22

            total = (
                0.24 * intent_score
                + 0.20 * relevance
                + 0.10 * item.get("familiarity", 0.0)
                + 0.16 * transition_fit
                + 0.14 * curve_fit
                + 0.08 * novelty_fit
                + 0.05 * item.get("audio_fit_score", 0.0)
                + 0.03 * item.get("taste_fit", 0.0)
                - jump_penalty
                - tempo_jump_penalty
                - repeat_penalty
                - style_penalty
                - language_penalty
                - familiar_cap_penalty
            )

            if best_idx is None or total > best_total:
                best_total = total
                best_idx = i

        if best_idx is None:
            break

        picked = remaining.pop(best_idx)
        picked_track = picked["track"]
        picked_features = audio_features_map.get(picked_track.get("id"), {})
        ordered.append(picked_track)
        ordered_meta.append(picked)

        if picked.get("primary_artist"):
            artist_counts[picked["primary_artist"]] += 1
        novelty_counts[picked.get("novelty", "adjacent")] += 1
        if picked.get("language") != "unknown":
            language_counts[picked["language"]] += 1

        prev_track = picked_track
        prev_energy = estimate_energy(picked_track, activity, mood, picked_features)
        prev_tempo = _get_tempo(picked_track, picked_features)

        if len(ordered) >= desired_count:
            break

    return ordered


def trim_to_duration(ordered_tracks: List[dict], duration_minutes: int) -> Tuple[List[dict], int]:
    if not ordered_tracks:
        return [], 0

    target_ms = int(duration_minutes * 60 * 1000)
    min_ms = int(target_ms * 0.92)
    max_ms = int(target_ms * 1.05)

    selected = []
    total = 0

    for track in ordered_tracks:
        dur = track.get("duration_ms", 0) or 0
        if total + dur <= max_ms:
            selected.append(track)
            total += dur

    if total < min_ms:
        for track in ordered_tracks[len(selected):]:
            dur = track.get("duration_ms", 0) or 0
            selected.append(track)
            total += dur
            if total >= min_ms:
                break

    return selected, total


def backfill_for_duration(scored: List[Dict], chosen_ids: set, duration_minutes: int) -> List[dict]:
    target_ms = int(duration_minutes * 60 * 1000)
    tracks = []
    total = 0

    for item in scored:
        track = item["track"]
        tid = track.get("id")
        if tid in chosen_ids:
            continue
        tracks.append(track)
        total += track.get("duration_ms", 0) or 0
        if total >= target_ms:
            break

    return tracks


def recommend_playlist(
    recent_items: list,
    top_tracks: list,
    top_artists: list,
    candidates: list,
    activity: str,
    mood: str,
    duration_minutes: int,
    audio_features_map: Optional[Dict[str, Dict[str, Any]]] = None,
    top_track_features_map: Optional[Dict[str, Dict[str, Any]]] = None,
    user_preferences: Optional[Dict[str, Any]] = None,
) -> Tuple[List[dict], int]:
    if not candidates:
        return [], 0

    audio_features_map = audio_features_map or {}
    top_track_features_map = top_track_features_map or {}
    user_preferences = user_preferences or {}
    desired_count = estimate_required_track_count(duration_minutes)

    scored = score_candidates(
        recent_items=recent_items,
        top_tracks=top_tracks,
        top_artists=top_artists,
        candidates=candidates,
        activity=activity,
        mood=mood,
        duration_minutes=duration_minutes,
        audio_features_map=audio_features_map,
        top_track_features_map=top_track_features_map,
        user_preferences=user_preferences,
    )

    if not scored:
        return [], 0

    ordered = sequence_tracks(
        scored_tracks=scored,
        activity=activity,
        mood=mood,
        desired_count=desired_count,
        audio_features_map=audio_features_map,
    )

    selected, total = trim_to_duration(ordered, duration_minutes)
    min_required_tracks = max(12, duration_minutes // 5)

    if total < int(duration_minutes * 60 * 1000 * 0.90) or len(selected) < min_required_tracks:
        chosen_ids = {t.get("id") for t in selected if t.get("id")}
        extras = backfill_for_duration(scored, chosen_ids, duration_minutes)
        merged = selected + extras
        selected, total = trim_to_duration(merged, duration_minutes)

    if total < int(duration_minutes * 60 * 1000 * 0.85):
        fallback = [item["track"] for item in scored[:max(desired_count * 2, 40)]]
        selected, total = trim_to_duration(fallback, duration_minutes)

    return selected, total