"""
SmartNotes — OCR Performance Evaluation Metrics
Calculates standard Word Error Rate (WER) and Character Error Rate (CER)
using Levenshtein edit distance between ground truth and hypothesis strings.
"""

def levenshtein_distance(seq1, seq2):
    """Computes minimum edit distance (insertions, deletions, substitutions)."""
    m, n = len(seq1), len(seq2)
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if seq1[i - 1] == seq2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(
                    dp[i - 1][j],      # deletion
                    dp[i][j - 1],      # insertion
                    dp[i - 1][j - 1]   # substitution
                )
    return dp[m][n]

def calculate_cer(reference, hypothesis):
    """
    Character Error Rate:
    CER = (Substitutions + Deletions + Insertions) / Total Reference Characters
    """
    ref_chars = list(reference)
    hyp_chars = list(hypothesis)
    if not ref_chars:
        return 0.0 if not hyp_chars else 1.0
    dist = levenshtein_distance(ref_chars, hyp_chars)
    return round((dist / len(ref_chars)) * 100.0, 2)

def calculate_wer(reference, hypothesis):
    """
    Word Error Rate:
    WER = (Substitutions + Deletions + Insertions) / Total Reference Words
    """
    ref_words = reference.strip().split()
    hyp_words = hypothesis.strip().split()
    if not ref_words:
        return 0.0 if not hyp_words else 1.0
    dist = levenshtein_distance(ref_words, hyp_words)
    return round((dist / len(ref_words)) * 100.0, 2)

def evaluate_ocr_sample(reference_text, extracted_text, processing_time_sec=0.0):
    """
    Evaluates an OCR extraction against reference ground truth.
    Returns:
    - cer: Character Error Rate (%)
    - wer: Word Error Rate (%)
    - processing_time_sec: float
    - reference_words: int
    - extracted_words: int
    """
    cer = calculate_cer(reference_text, extracted_text)
    wer = calculate_wer(reference_text, extracted_text)
    return {
        'cer_percent': cer,
        'wer_percent': wer,
        'accuracy_character_percent': max(0.0, round(100.0 - cer, 2)),
        'accuracy_word_percent': max(0.0, round(100.0 - wer, 2)),
        'processing_time_sec': round(processing_time_sec, 3),
        'ref_word_count': len(reference_text.split()),
        'hyp_word_count': len(extracted_text.split())
    }
