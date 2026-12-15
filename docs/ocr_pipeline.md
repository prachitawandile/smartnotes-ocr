# OCR & Image Processing Pipeline: SmartNotes

## 1. Overview of the Pipeline
The core product principle of SmartNotes is: **Do NOT automatically save OCR results**. 

Handwriting styles, uneven classroom lighting, mobile phone shadows, and page angles introduce noise. SmartNotes solves this with an understandable, deterministic computer vision and OCR workflow:

```
[Uploaded Image]
       |
       v
1. Image Quality Assessment (OpenCV)
   - Luminance / Brightness check
   - Laplacian variance blur detection
   - Contrast standard deviation
   - Edge / Text region presence
       |
       v
2. Image Preprocessing (OpenCV)
   - Deskewing via Hough transform / text angle
   - Grayscale conversion
   - CLAHE (Adaptive Histogram Equalization)
   - Bilateral filter (Stroke-preserving denoising)
   - Optional adaptive thresholding
       |
       v
3. Optical Character Recognition (OCR)
   - Primary: EasyOCR (PyTorch CRNN Handwriting Model)
   - Alternate: Tesseract OCR (LSTM Model)
       |
       v
4. Confidence & Quality Analysis
   - Token-level confidence mapping
   - Uncertain words identification (<70%)
   - Average OCR confidence calculation
       |
       v
5. Smart Organization & Duplicate Detection
   - Academic syllabus keyword scoring
   - Subject & topic suggestions
   - Jaccard similarity duplicate warning
       |
       v
6. Split-Screen Review Studio (Human-in-the-Loop)
   - Student inspects handwriting vs text
   - Corrects mistakes directly
   - Applies suggestions
       |
       v
[Committed to SQLite Database]
```

## 2. Technical Details of Each Stage

### Stage 1: OpenCV Image Quality Assessment (`ocr/quality.py`)
- **Brightness Evaluation:** Calculated as the mean intensity across grayscale pixels $\mu = \frac{1}{N} \sum I(x, y)$. Values between 90 and 220 are rated optimal.
- **Blur Detection (Variance of the Laplacian):** The Laplacian operator measures 2nd order spatial derivatives $\nabla^2 f = \frac{\partial^2 f}{\partial x^2} + \frac{\partial^2 f}{\partial y^2}$. Rapid intensity transitions (sharp edges) produce high variance $\sigma^2 > 120$. Blurry images produce low variance $< 50$.
- **Contrast Check:** Calculated as standard deviation $\sigma = \sqrt{\frac{1}{N}\sum(I(x,y) - \mu)^2}$. Standard deviation $< 25$ indicates washed-out or low contrast pages.
- **Text Region Detection:** Canny edge density confirms the presence of stroke structures before invoking heavy deep learning inference.

### Stage 2: Preprocessing Pipeline (`ocr/preprocessing.py`)
1. **Deskewing:** Detects page tilt using Hough Line Transform (`cv2.HoughLinesP`). Analyzes near-horizontal lines ($-45^\circ \le \theta \le 45^\circ$) and rotates the affine matrix by the median angle.
2. **CLAHE (Contrast Limited Adaptive Histogram Equalization):** Rather than global histogram equalization which amplifies background noise, CLAHE operates on localized $8 \times 8$ pixel tiles, limiting contrast amplification to prevent glare.
3. **Bilateral Denoising (`cv2.bilateralFilter`):** Unlike standard Gaussian blur which smears handwriting ink, bilateral filtering smooths pixel variations only when intensities are similar, preserving sharp character boundaries while eliminating paper grain.

### Stage 3: Text Extraction (`ocr/text_extraction.py`)
- **EasyOCR (Deep Learning Fallback & Default):** Uses a Convolutional Recurrent Neural Network (CRNN) with Connectionist Temporal Classification (CTC) loss. Excellent for continuous cursive and varied handwriting styles.
- **Tesseract OCR:** Utilizes line-finding, baseline fitting, and an LSTM recurrent neural network.

### Stage 4: Confidence & Uncertain Word Highlighting (`ocr/confidence.py`)
Each recognized token provides a probability $P(\text{word})$. Tokens with $P(\text{word}) < 70\%$ are flagged as `needs_review: true`.
In the UI, these words appear as interactive review chips. Clicking a chip immediately highlights the word in the editor textarea.
