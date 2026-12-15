"""Word-level OCR confidence aggregation and quality rating helper."""


def _rate_confidence(avg_conf):
    """Map an average confidence percentage to a human-readable quality tier."""
    if avg_conf >= 88:
        return 'High'
    if avg_conf >= 75:
        return 'Good'
    if avg_conf >= 60:
        return 'Fair'
    return 'Low'


def analyze_confidence(words_data, threshold=70.0):
    """Aggregate word-level OCR confidence scores and flag low-confidence words for review."""
    if not words_data:
        return {
            'average_confidence': 0.0,
            'total_words': 0,
            'confident_words_count': 0,
            'review_words_count': 0,
            'words': [],
            'summary_text': 'No text detected',
            'quality_rating': 'Low'
        }

    formatted_words = []
    total_conf = 0.0
    confident_count = 0
    review_count = 0

    for item in words_data:
        if isinstance(item, dict):
            word = item.get('word', '').strip()
            conf = float(item.get('confidence', 0.0))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            word = str(item[0]).strip()
            conf = float(item[1])
        else:
            continue

        if not word:
            continue

        # EasyOCR returns 0..1 probabilities whereas Tesseract returns 0..100 percentages
        if 0.0 < conf <= 1.0:
            conf = conf * 100.0
        conf = max(0.0, min(100.0, round(conf, 1)))

        needs_review = conf < threshold
        if needs_review:
            review_count += 1
        else:
            confident_count += 1

        total_conf += conf
        formatted_words.append({
            'word': word,
            'confidence': conf,
            'needs_review': needs_review
        })

    total_words = len(formatted_words)
    avg_conf = round(total_conf / total_words, 1) if total_words > 0 else 0.0

    return {
        'average_confidence': avg_conf,
        'total_words': total_words,
        'confident_words_count': confident_count,
        'review_words_count': review_count,
        'words': formatted_words,
        'summary_text': f"{confident_count} words recognized confidently, {review_count} words need review",
        'quality_rating': _rate_confidence(avg_conf)
    }
