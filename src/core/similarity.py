import re
import math
from collections import Counter


def tokenize(text):
    if not text:
        return []
    text = text.lower()
    text = re.sub(r'[^\w\s]', ' ', text)
    tokens = text.split()
    stop_words = {
        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
        'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by', 'from',
        'and', 'but', 'or', 'not', 'so', 'this', 'that', 'it', 'its',
    }
    return [t for t in tokens if t not in stop_words and len(t) > 1]


def jaccard_similarity(text1, text2):
    tokens1 = set(tokenize(text1))
    tokens2 = set(tokenize(text2))
    if not tokens1 and not tokens2:
        return 0.0
    intersection = tokens1 & tokens2
    union = tokens1 | tokens2
    if not union:
        return 0.0
    return len(intersection) / len(union)


def cosine_similarity(text1, text2):
    tokens1 = tokenize(text1)
    tokens2 = tokenize(text2)
    if not tokens1 or not tokens2:
        return 0.0
    counter1 = Counter(tokens1)
    counter2 = Counter(tokens2)
    all_words = set(counter1.keys()) | set(counter2.keys())
    dot_product = sum(counter1.get(w, 0) * counter2.get(w, 0) for w in all_words)
    magnitude1 = math.sqrt(sum(v ** 2 for v in counter1.values()))
    magnitude2 = math.sqrt(sum(v ** 2 for v in counter2.values()))
    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0
    return dot_product / (magnitude1 * magnitude2)


def combined_similarity(text1, text2):
    return 0.5 * jaccard_similarity(text1, text2) + 0.5 * cosine_similarity(text1, text2)


def find_best_duplicate(item_text, candidates, threshold=0.8):
    best_match = None
    best_sim = 0.0
    for candidate in candidates:
        sim = combined_similarity(item_text, candidate["text"])
        if sim > best_sim:
            best_sim = sim
            best_match = candidate
    if best_match and best_sim >= threshold:
        return {
            "number": best_match["number"],
            "similarity": round(best_sim, 2),
            "title": best_match.get("title", ""),
        }
    return None
