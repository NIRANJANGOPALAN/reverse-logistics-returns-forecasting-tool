import json
import os

import numpy as np

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

try:
    import plotly  # noqa: F401

    PLOTLY_AVAILABLE = True
except ModuleNotFoundError:
    PLOTLY_AVAILABLE = False
 
try:
    from sklearn.decomposition import PCA

    SKLEARN_AVAILABLE = True
except (ModuleNotFoundError, ImportError):
    PCA = None
    SKLEARN_AVAILABLE = False

try:
    from sentence_transformers import SentenceTransformer

    USE_ST = True
except Exception:
    SentenceTransformer = None
    USE_ST = False

_sentence_model = None


def get_sentence_model():
    global _sentence_model
    if not USE_ST:
        raise RuntimeError(
            "sentence-transformers is required for semantic embeddings. "
            "Install it with `pip install sentence-transformers` or use requirements.txt."
        )
    if _sentence_model is None:
        _sentence_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _sentence_model


def get_dependency_status() -> dict:
    missing = []
    if not PLOTLY_AVAILABLE:
        missing.append("plotly")
    if not USE_ST:
        missing.append("sentence-transformers")
    if not SKLEARN_AVAILABLE:
        missing.append("scikit-learn")

    return {
        "missing_packages": missing,
        "embedding_mode": f"semantic ({EMBEDDING_MODEL_NAME})" if USE_ST else "unavailable",
        "plotly_ready": PLOTLY_AVAILABLE,
        "sklearn_ready": SKLEARN_AVAILABLE,
        "sentence_transformers_ready": USE_ST,
        "text3d_ready": PLOTLY_AVAILABLE and USE_ST and SKLEARN_AVAILABLE,
    }


def load_texts(input_path):
    ext = os.path.splitext(input_path)[1].lower()

    if ext == ".txt":
        with open(input_path, "r", encoding="utf-8") as f:
            texts = [line.strip() for line in f if line.strip()]
        return texts

    if ext == ".json":
        with open(input_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            if len(data) == 0:
                return []
            if isinstance(data[0], str):
                return [x.strip() for x in data if str(x).strip()]
            if isinstance(data[0], dict) and "text" in data[0]:
                return [str(x["text"]).strip() for x in data if str(x.get("text", "")).strip()]
        raise ValueError("JSON must be a list of strings or a list of objects with a 'text' field.")

    raise ValueError("Unsupported file type. Use .txt or .json")


def load_texts_from_bytes(contents: bytes, filename: str):
    ext = os.path.splitext(filename)[1].lower()

    if ext == ".txt":
        text = contents.decode("utf-8")
        return [line.strip() for line in text.splitlines() if line.strip()]

    if ext == ".json":
        data = json.loads(contents.decode("utf-8"))
        if isinstance(data, list):
            if len(data) == 0:
                return []
            if isinstance(data[0], str):
                return [x.strip() for x in data if str(x).strip()]
            if isinstance(data[0], dict) and "text" in data[0]:
                return [str(x["text"]).strip() for x in data if str(x.get("text", "")).strip()]
        raise ValueError("JSON must be a list of strings or a list of objects with a 'text' field.")

    raise ValueError("Unsupported file type. Use .txt or .json")


def _reduce_to_3d_numpy(embeddings: np.ndarray) -> np.ndarray:
    centered = embeddings - embeddings.mean(axis=0)
    components = min(3, centered.shape[0], centered.shape[1])
    _, _, vh = np.linalg.svd(centered, full_matrices=False)
    coords = centered @ vh[:components].T

    if coords.shape[1] < 3:
        coords = np.pad(coords, ((0, 0), (0, 3 - coords.shape[1])), constant_values=0)
    return coords


def embed_texts(texts):
    model = get_sentence_model()
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return np.array(embeddings)


def reduce_to_3d(embeddings):
    components = min(3, embeddings.shape[0], embeddings.shape[1])
    if components == 0:
        return np.zeros((embeddings.shape[0], 3))

    if SKLEARN_AVAILABLE:
        pca = PCA(n_components=components, random_state=42)
        coords = pca.fit_transform(embeddings)
    else:
        coords = _reduce_to_3d_numpy(embeddings)

    if coords.shape[1] < 3:
        coords = np.pad(coords, ((0, 0), (0, 3 - coords.shape[1])), constant_values=0)
    return coords


def build_similarity_matrix(embeddings):
    # Embeddings are L2-normalized by sentence-transformers.
    return embeddings @ embeddings.T


def build_visualization_data(
    texts: list[str],
    coords: np.ndarray,
    embeddings: np.ndarray,
    top_n: int = 10,
) -> dict:
    sim_matrix = build_similarity_matrix(embeddings)
    neighbor_lists = []
    for i in range(len(texts)):
        related = find_related_texts(sim_matrix, i, texts, top_n=top_n)
        neighbor_lists.append(
            [{"index": idx, "score": score, "text": text} for idx, text, score in related]
        )

    return {
        "texts": texts,
        "coords": coords.tolist(),
        "neighbors": neighbor_lists,
        "top_n": top_n,
    }


def find_related_texts(sim_matrix, idx, texts, top_n=5):
    sims = sim_matrix[idx].copy()
    sims[idx] = -1
    best = np.argsort(-sims)[:top_n]
    return [(int(i), texts[i], float(sims[i])) for i in best]
