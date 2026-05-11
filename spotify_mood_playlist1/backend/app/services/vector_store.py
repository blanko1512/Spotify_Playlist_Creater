import os
from gensim.models import KeyedVectors

VECTORS_PATH = os.path.join("data", "models", "song_vectors.kv")

_vectors = None

def load_vectors():
    global _vectors
    if _vectors is None:
        _vectors = KeyedVectors.load(VECTORS_PATH, mmap="r")
    return _vectors

def get_similar_tracks(track_uri: str, topn: int = 10):
    vectors = load_vectors()
    if track_uri not in vectors:
        return []
    return vectors.most_similar(track_uri, topn=topn)