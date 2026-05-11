def build_playlist_by_duration(scored_tracks, target_minutes):
    target_ms = target_minutes * 60 * 1000
    selected = []
    total = 0

    for item in sorted(scored_tracks, key=lambda x: x["score"], reverse=True):
        dur = item["track"]["duration_ms"]
        if total + dur <= target_ms + 180000:
            selected.append(item["track"])
            total += dur
        if total >= target_ms - 120000:
            break

    return selected, total