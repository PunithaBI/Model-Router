"""
TIER 2: Vector similarity routing.

Instead of exact keyword matching (tier 1), this converts the prompt into a
numeric vector and compares it against the vectors of every example in
training_data.py, picking the label of whichever reference example is
CLOSEST in meaning (cosine similarity) — even if it shares no exact words.

HONEST LIMITATION: this uses TF-IDF vectors (word-frequency statistics),
not a real neural embedding model (like sentence-transformers or an OpenAI/
Cohere embeddings API). TF-IDF still captures word overlap and importance,
but it does NOT understand true semantic meaning the way a neural embedding
does — e.g. it won't necessarily know "difficult" and "complex" are related
if they never co-occur in the training examples. This was a deliberate
choice to keep the project's dependencies light (no large model download),
while still demonstrating the real underlying idea of tier 2: compare
VECTORS, not just exact keyword substrings.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.services.training_data import TRAINING_DATA

_prompts = [ex["prompt"] for ex in TRAINING_DATA]
_labels = [ex["label"] for ex in TRAINING_DATA]

# Fit once at import time — the reference set is small and fixed, so this
# is fast and doesn't need to be repeated per-request.
_vectorizer = TfidfVectorizer()
_reference_vectors = _vectorizer.fit_transform(_prompts)


def estimate_complexity_by_similarity(prompt: str) -> tuple[str, str]:
    """
    Returns (label, explanation). label is 'cheap' or 'strong', matching
    whichever training example the prompt is most similar to in vector space.
    """
    prompt_vector = _vectorizer.transform([prompt])
    similarities = cosine_similarity(prompt_vector, _reference_vectors)[0]

    best_index = similarities.argmax()
    best_score = similarities[best_index]
    best_label = _labels[best_index]
    best_match_prompt = _prompts[best_index]

    explanation = (
        f"tier-2 similarity match (score={best_score:.2f}) to training "
        f"example '{best_match_prompt[:50]}...' labeled '{best_label}'"
    )
    return best_label, explanation
