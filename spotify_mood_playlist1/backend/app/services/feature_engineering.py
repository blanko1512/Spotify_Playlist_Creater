from collections import Counter

MOOD_ACTIVITY_RULES = {
    ("gym", "aggressive"): {"popularity_min": 55, "keywords": ["workout", "gym", "beast mode", "power"]},
    ("study", "calm"): {"popularity_min": 35, "keywords": ["focus", "deep focus", "instrumental", "coding"]},
    ("work", "productive"): {"popularity_min": 40, "keywords": ["productivity", "concentration", "workflow"]},
    ("run", "energetic"): {"popularity_min": 50, "keywords": ["running", "cardio", "hiit", "speed"]},
}

def build_user_profile(recent_items, top_tracks, top_artists):
    artist_counter = Counter()
    track_counter = Counter()

    for item in recent_items:
        t = item["track"]
        track_counter[t["id"]] += 1
        for a in t["artists"]:
            artist_counter[a["id"]] += 2

    for idx, t in enumerate(top_tracks):
        track_counter[t["id"]] += max(10 - idx, 1)
        for a in t["artists"]:
            artist_counter[a["id"]] += max(10 - idx, 1)

    for idx, a in enumerate(top_artists):
        artist_counter[a["id"]] += max(15 - idx, 1)

    return {
        "favorite_artists": [a for a, _ in artist_counter.most_common(10)],
        "favorite_tracks": [t for t, _ in track_counter.most_common(10)]
    }

def get_rule(activity: str, mood: str):
    return MOOD_ACTIVITY_RULES.get((activity.lower(), mood.lower()), {
        "popularity_min": 35,
        "keywords": [activity, mood]
    })

def score_track(track, profile, rule):
    score = 0
    popularity = track.get("popularity", 0)
    if popularity >= rule["popularity_min"]:
        score += 20

    artist_ids = [a["id"] for a in track.get("artists", [])]
    affinity_matches = len(set(artist_ids) & set(profile["favorite_artists"]))
    score += affinity_matches * 15

    if track["id"] in profile["favorite_tracks"]:
        score += 25

    duration_ms = track.get("duration_ms", 0)
    if 120000 <= duration_ms <= 320000:
        score += 10

    score += min(popularity, 100) * 0.3
    return score