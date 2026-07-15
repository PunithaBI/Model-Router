"""
TIER 3: A genuinely trained classifier — logistic regression trained on
TF-IDF features from training_data.py, predicting 'cheap' or 'strong'
directly from the model's learned weights, rather than comparing to
examples live at request time (that's tier 2's job).

HONEST LIMITATION, stated plainly: RouteLLM trains its classifiers on
80,000+ REAL human preference comparisons — actual people judging actual
model outputs. This classifier is trained on 40 hand-labeled examples
written by one person (me, building this project), with no real output
quality data behind the labels at all, because the mock models in this
project return canned text regardless of input, so there IS no real quality
signal to learn from.

This module is genuinely useful for demonstrating HOW tier 3 mechanically
works — a real scikit-learn model, really trained, really making
predictions from learned weights — but the resulting accuracy should be
read as 'proof the mechanism works,' not 'proof this specific classifier
is production-ready.' Closing this gap for real would require replacing
the mock models with real LLM calls and collecting real quality judgments,
which is a materially bigger project than this one.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from app.services.training_data import TRAINING_DATA

_prompts = [ex["prompt"] for ex in TRAINING_DATA]
_labels = [ex["label"] for ex in TRAINING_DATA]

# Train once at import time — the dataset is tiny (40 examples), so this
# takes milliseconds. A production system would train offline and load a
# saved model file instead of retraining on every process start.
_vectorizer = TfidfVectorizer()
_X_train = _vectorizer.fit_transform(_prompts)

_classifier = LogisticRegression(max_iter=1000)
_classifier.fit(_X_train, _labels)


def predict_with_classifier(prompt: str) -> tuple[str, str, float]:
    """
    Returns (label, explanation, confidence). label is 'cheap' or 'strong',
    predicted directly by the trained model's learned weights.
    """
    prompt_vector = _vectorizer.transform([prompt])
    predicted_label = _classifier.predict(prompt_vector)[0]

    # predict_proba gives a confidence score for each class
    probabilities = _classifier.predict_proba(prompt_vector)[0]
    class_index = list(_classifier.classes_).index(predicted_label)
    confidence = probabilities[class_index]

    explanation = (
        f"tier-3 trained classifier predicted '{predicted_label}' "
        f"(confidence={confidence:.2f}, trained on {len(TRAINING_DATA)} examples)"
    )
    return predicted_label, explanation, round(float(confidence), 3)
