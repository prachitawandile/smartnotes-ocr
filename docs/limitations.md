# Limitations & Real-World Constraints: SmartNotes

In accordance with honest engineering and placement interview standards, SmartNotes recognizes that OCR on unconstrained human handwriting is an inherently challenging domain. The system does not claim to solve every edge case perfectly; instead, it is designed to fail gracefully, warn the user, and maintain human-in-the-loop oversight.

## 1. Complex Handwriting Variations
- **Extreme Cursive or Slanted Scripts:** Highly personalized handwriting or cursive with overlapping ascenders and descenders can lead to lower character recognition confidence.
- **Stroke Thickness & Ink Bleed:** Writing on thin paper with fountain pens or markers can cause bleed-through from reverse pages, occasionally misinterpreted as punctuation or stray characters.
- **Handling Strategy:** The split-screen editor highlights low-confidence words (<70%) and provides 1-click word location for fast manual correction.

## 2. Mathematical Equations & Formulas
- Standard OCR engines are trained primarily on natural language lexicons. Multi-level fractions ($\frac{a+b}{c}$), square roots ($\sqrt{x}$), integrals ($\int$), and complex subscript/superscript notation are frequently misparsed into linear alphanumeric strings.
- **Handling Strategy:** SmartNotes preserves the high-resolution original handwritten image alongside the transcribed text so students can always refer back to exact mathematical derivations and diagrams.

## 3. Tables & Multi-Column Layouts
- Complex multi-column notes or freehand comparison tables may have their columns interleaved if lines are read strictly horizontally.
- **Handling Strategy:** Standard preprocessing modes preserve paragraph breaks, while the user can reformat or correct layout structures in the digital note editor.

## 4. Visual Artifacts & Camera Distortion
- **Perspective Skew:** While SmartNotes automatically deskews near-horizontal pages, extreme perspective distortion (taking a photo from a 45-degree angle) requires manual cropping.
- **Uneven Lighting & Shadows:** Mobile phone shadows cast across half of a notebook page can degrade OCR accuracy in the darkened region.
- **Handling Strategy:** The OpenCV quality check evaluates brightness and blur prior to OCR, warning the student before heavy processing begins.

## 5. Multilingual & Mixed-Language Notes
- Notes mixing English technical terms with regional languages (e.g., Hinglish or Hindi script annotations) require specific multi-language models. While the architecture supports multi-language lists, optimal recognition occurs when language is declared before processing.
