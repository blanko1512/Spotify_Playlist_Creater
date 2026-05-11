import os
import glob

# Automatic saari JSON files dhund lega
data_dir = os.path.join("data", "million_playlist", "data")
json_files = glob.glob(os.path.join(data_dir, "mpd.slice.*.json"))

print(f"Total files found: {len(json_files)}")