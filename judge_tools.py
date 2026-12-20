# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "sentence-transformers",
#     "rapidfuzz",
# ]
# ///
"""Similarity judges for translation round-trip experiments.

Usage:
    uv run judge_tools.py FILE_A FILE_B

Prints JSON with:
    levenshtein_sim  - normalized character edit similarity, 0..1 (rapidfuzz)
    cosine_sim       - embedding cosine similarity (paraphrase-multilingual-MiniLM-L12-v2)
    cosine_distance  - 1 - cosine_sim
"""
import argparse
import json
import sys

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
_model = None


def _get_model():
    """Load the embedding model once (lazy, so levenshtein works without it)."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def levenshtein_sim(a: str, b: str) -> float:
    """1 - (edit distance / max length); 1.0 = identical strings."""
    from rapidfuzz.distance import Levenshtein
    if not a and not b:
        return 1.0
    return float(Levenshtein.normalized_similarity(a, b))


def cosine_sim(a: str, b: str) -> float:
    """Cosine similarity between the two sentence embeddings."""
    from sentence_transformers import util
    emb = _get_model().encode([a, b], convert_to_tensor=True, normalize_embeddings=True)
    return float(util.cos_sim(emb[0], emb[1]).item())


def cosine_distance(a: str, b: str) -> float:
    """1 - cosine similarity (0 = same meaning direction)."""
    return 1.0 - cosine_sim(a, b)


def judge(a: str, b: str) -> dict:
    cs = cosine_sim(a, b)
    return {
        "levenshtein_sim": round(levenshtein_sim(a, b), 4),
        "cosine_sim": round(cs, 4),
        "cosine_distance": round(1.0 - cs, 4),
        "model": MODEL_NAME,
    }


def _read(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError as e:
        sys.exit(json.dumps({"error": f"cannot read {path}: {e}"}))


def main(argv=None):
    p = argparse.ArgumentParser(description="Compare two text files.")
    p.add_argument("file_a")
    p.add_argument("file_b")
    args = p.parse_args(argv)
    a, b = _read(args.file_a), _read(args.file_b)
    result = {"file_a": args.file_a, "file_b": args.file_b, **judge(a, b)}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
