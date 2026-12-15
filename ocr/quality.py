"""OpenCV image quality analyzer checking brightness, blur, contrast, and text edge density."""

import cv2
import numpy as np


def _measure_active_sharpness(gray, height, width):
    """Measure Laplacian sharpness and local contrast on 32x32 tiles that contain ink strokes."""
    # Computing Laplacian globally averages in blank paper margins and falsely lowers sharpness;
    # sampling only tiles with pixel std > 10 isolates actual handwritten strokes.
    tile_size = 32
    active_laplacians = []
    active_contrasts = []

    for y in range(0, height - tile_size, tile_size):
        for x in range(0, width - tile_size, tile_size):
            tile = gray[y:y + tile_size, x:x + tile_size]
            t_std = float(np.std(tile))
            if t_std > 10.0:
                active_laplacians.append(float(cv2.Laplacian(tile, cv2.CV_64F).var()))
                active_contrasts.append(t_std)

    if active_laplacians:
        # 85th percentile captures stroke crispness while ignoring outlier noise specks
        return float(np.percentile(active_laplacians, 85)), float(np.mean(active_contrasts))
    return float(cv2.Laplacian(gray, cv2.CV_64F).var()), float(np.std(gray))


def _score_quality_metrics(mean_brightness, sharpness_metric, contrast_range, effective_contrast, total_edges, edge_density):
    """Compute a 0-100 composite quality score from brightness, sharpness, contrast, and edges."""
    if 90 <= mean_brightness <= 235:
        brightness_score = 30
    elif 65 <= mean_brightness < 90 or 235 < mean_brightness <= 250:
        brightness_score = 20
    else:
        brightness_score = 8

    sharpness_score = 35 if sharpness_metric >= 100 else (25 if sharpness_metric >= 45 else 10)

    if contrast_range >= 70 or effective_contrast >= 25:
        contrast_score = 20
    elif contrast_range >= 40:
        contrast_score = 14
    else:
        contrast_score = 6

    if total_edges > 2000 or edge_density >= 0.008:
        text_score = 15
    elif total_edges > 500 or edge_density >= 0.002:
        text_score = 10
    else:
        text_score = 4

    return min(100, int(brightness_score + sharpness_score + contrast_score + text_score))


def _build_quality_feedback(mean_brightness, sharpness_metric, contrast_range, width, height):
    """Generate human-readable quality check items and capture improvement suggestions."""
    checks = []
    suggestions = []

    if 90 <= mean_brightness <= 235:
        checks.append({'text': 'Lighting and brightness optimal', 'type': 'success'})
    elif mean_brightness < 90:
        checks.append({'text': 'Page is somewhat dark or shadowed', 'type': 'warning'})
        suggestions.append('Use "Smart Document Scanner" mode to remove background shadows, or improve ambient lighting.')
    else:
        checks.append({'text': 'Page has bright highlights or glare', 'type': 'warning'})
        suggestions.append('Avoid direct camera flash on glossy paper.')

    if sharpness_metric >= 100:
        checks.append({'text': 'Handwriting strokes are sharp and clear', 'type': 'success'})
    elif sharpness_metric >= 45:
        checks.append({'text': 'Acceptable stroke clarity with minor blur', 'type': 'warning'})
        suggestions.append('Rest your device on the table to keep the camera steady.')
    else:
        checks.append({'text': 'Noticeable blur detected', 'type': 'error'})
        suggestions.append('Retake photo with camera focused directly on the handwriting.')

    if width >= 800 or height >= 800:
        checks.append({'text': f'Good photo resolution ({width}x{height})', 'type': 'success'})
    else:
        checks.append({'text': f'Low photo resolution ({width}x{height})', 'type': 'warning'})
        suggestions.append('Take photo closer to the notebook page for higher resolution.')

    if contrast_range >= 50:
        checks.append({'text': 'High ink-to-paper contrast', 'type': 'success'})
    else:
        checks.append({'text': 'Low ink contrast against paper', 'type': 'warning'})
        suggestions.append('Try the "Smart Document Scanner" mode to maximize ink contrast.')

    if not suggestions:
        suggestions.append('Image quality is well suited for OCR handwriting extraction.')

    return checks, suggestions


def analyze_image_quality(image_path):
    """Evaluate image brightness, sharpness, contrast, and text presence for OCR readiness."""
    img = cv2.imread(image_path)
    if img is None:
        return {
            'status': 'POOR',
            'score': 0,
            'checks': [{'text': 'Could not read image file', 'type': 'error'}],
            'suggestions': ['Please upload a valid JPG or PNG image file.'],
            'resolution': '0x0',
            'dimensions': {'width': 0, 'height': 0},
            'metrics': {'brightness': 0, 'sharpness': 0, 'contrast': 0, 'edge_density': 0}
        }

    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img

    mean_brightness = float(np.mean(gray))
    sharpness_metric, effective_contrast = _measure_active_sharpness(gray, h, w)

    # 95th-5th percentile range resists single-pixel hot/dead noise compared to min-max
    p95, p5 = np.percentile(gray, [95, 5])
    contrast_range = float(p95 - p5)

    edges = cv2.Canny(gray, 50, 150)
    total_edges = int(np.sum(edges > 0))
    edge_density = float(total_edges / (h * w))

    total_score = _score_quality_metrics(
        mean_brightness, sharpness_metric, contrast_range, effective_contrast, total_edges, edge_density
    )
    checks, suggestions = _build_quality_feedback(mean_brightness, sharpness_metric, contrast_range, w, h)

    if total_score >= 68 and sharpness_metric >= 50:
        status = 'GOOD'
    elif total_score >= 42:
        status = 'MODERATE'
    else:
        status = 'POOR'

    return {
        'status': status,
        'score': total_score,
        'checks': checks,
        'suggestions': suggestions,
        'resolution': f"{w}x{h}",
        'dimensions': {'width': w, 'height': h},
        'metrics': {
            'brightness': round(mean_brightness, 1),
            'sharpness': round(sharpness_metric, 1),
            'contrast': round(contrast_range, 1),
            'edge_density': round(edge_density * 100, 2)
        }
    }
