import os
import glob
import json

def load_playlists(data_dir: str, max_files: int = 10):
    files = sorted(glob.glob(os.path.join(data_dir, "mpd.slice.*.json")))[:max_files]
    playlists = []

    for file_path in files:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        for playlist in data.get("playlists", []):
            tracks = playlist.get("tracks", [])
            uris = [t.get("track_uri") for t in tracks if t.get("track_uri")]
            if len(uris) >= 5:
                playlists.append(uris)

    return playlists