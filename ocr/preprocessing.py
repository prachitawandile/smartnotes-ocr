"""OpenCV image preprocessing pipeline for deskewing, margin cropping, and lighting normalization."""

import cv2
import numpy as np
import os
import math


def deskew_image(image):
    """Detect notebook page tilt using Hough lines and rotate back to horizontal."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    # Ruled notebook lines and text baselines form strong straight segments for Hough transform
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=100, minLineLength=100, maxLineGap=20)
    
    if lines is not None and len(lines) > 0:
        angles = []
        for line in lines:
            pts = line.reshape(-1)
            if len(pts) >= 4:
                x1, y1, x2, y2 = int(pts[0]), int(pts[1]), int(pts[2]), int(pts[3])
                angle = math.degrees(math.atan2(float(y2 - y1), float(x2 - x1)))
                # Restrict to near-horizontal lines to ignore vertical margins
                if -45 <= angle <= 45:
                    angles.append(angle)
                
        if len(angles) >= 3:
            # Median resists outlier diagonal strokes better than mean
            median_angle = float(np.median(angles))
            if abs(median_angle) > 0.5:
                (h, w) = image.shape[:2]
                center = (w // 2, h // 2)
                M = cv2.getRotationMatrix2D(center, median_angle, 1.0)
                rotated = cv2.warpAffine(
                    image, M, (w, h),
                    flags=cv2.INTER_CUBIC,
                    borderMode=cv2.BORDER_REPLICATE
                )
                return rotated, median_angle

    return image, 0.0


def rotate_image_file(image_path, direction='cw'):
    """Rotate an image file in-place by 90 degrees ('cw', 'ccw') or 180 degrees."""
    img = cv2.imread(image_path)
    if img is None:
        return False
    
    if direction == 'cw':
        rotated = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    elif direction == 'ccw':
        rotated = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
    elif direction == '180':
        rotated = cv2.rotate(img, cv2.ROTATE_180)
    else:
        return False
    
    cv2.imwrite(image_path, rotated)
    return True


def crop_content_margins(image, padding=20):
    """Trim wide empty borders around handwritten ink using Otsu thresholding."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    _, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    
    ys, xs = np.where(thresh > 0)
    if len(xs) > 100:
        x1 = max(0, int(xs.min()) - padding)
        x2 = min(image.shape[1], int(xs.max()) + padding)
        y1 = max(0, int(ys.min()) - padding)
        y2 = min(image.shape[0], int(ys.max()) + padding)
        if (x2 - x1) > 100 and (y2 - y1) > 50:
            return image[y1:y2, x1:x2], True
    return image, False


def _enhance_by_mode(img, mode):
    """Apply contrast or background-cleaning filter selected by mode ('original', 'clean', or CLAHE)."""
    if mode == 'original':
        return img, 'Original photo preserved'

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img
    if mode == 'clean':
        # Large-kernel median blur estimates uneven paper illumination so subtracting it removes shadows
        bg = cv2.medianBlur(gray, 31)
        diff = 255 - cv2.absdiff(gray, bg)
        norm = cv2.normalize(diff, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX, dtype=cv2.CV_8UC1)
        return norm, 'Cleaned paper background'

    # CLAHE boosts local ink-to-paper contrast in 8x8 tiles without blowing out bright paper regions
    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
    return clahe.apply(gray), 'Balanced contrast & ink sharpness'


def preprocess_image(input_path, output_path, mode='enhanced', auto_crop=False):
    """Preprocess a notebook image (resize, optional crop, deskew, enhance) and save to disk."""
    img = cv2.imread(input_path)
    if img is None:
        return {'success': False, 'error': 'Could not load input image', 'steps_applied': []}

    steps = []

    # Cap max dimension at 2400px to keep OCR fast and memory usage bounded on phone photos
    h, w = img.shape[:2]
    max_dim = 2400
    if max(h, w) > max_dim:
        scale = max_dim / float(max(h, w))
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)

    if auto_crop:
        img, cropped = crop_content_margins(img)
        if cropped:
            steps.append('Trimmed empty margins')

    img, skew_angle = deskew_image(img)
    if abs(skew_angle) > 0.5:
        steps.append(f'Aligned page angle ({skew_angle:.1f}°)')

    final_img, mode_step = _enhance_by_mode(img, mode)
    steps.append(mode_step)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    cv2.imwrite(output_path, final_img)

    return {
        'success': True,
        'processed_path': output_path,
        'steps_applied': steps,
        'skew_angle': round(skew_angle, 1)
    }
