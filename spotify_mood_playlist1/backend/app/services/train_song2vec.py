import os
from gensim.models import Word2Vec
from .data_loader import load_playlists

MODEL_DIR = "data/models"
MODEL_PATH = os.path.join(MODEL_DIR, "song2vec.model")
VECTORS_PATH = os.path.join(MODEL_DIR, "song_vectors.kv")

def train_song2vec():
    data_dir = os.path.join("data", "million_playlist", "data")
    playlists = load_playlists(data_dir, max_files=10)

    os.makedirs(MODEL_DIR, exist_ok=True)

    model = Word2Vec(
        sentences=playlists,
        vector_size=128,
        window=5,
        min_count=2,
        workers=4,
        sg=1,
        epochs=10,
    )

    model.save(MODEL_PATH)
    model.wv.save(VECTORS_PATH)

    print(f"Saved model to: {MODEL_PATH}")
    print(f"Saved vectors to: {VECTORS_PATH}")
    print(f"Vocabulary size: {len(model.wv)}")

if __name__ == "__main__":
    train_song2vec()