# Future Scope & Architectural Extensions: SmartNotes

SmartNotes is modularly structured so that 4th-year engineering concepts can readily scale into advanced research or production extensions without rewriting core abstractions.

## 1. Advanced Machine Learning & Deep Learning
- **Transformer-based Handwriting Models (TrOCR):** Upgrading from CRNN/CTC architectures to vision-encoder text-decoder models (such as Microsoft's TrOCR or Donut) for enhanced context-aware handwriting transcription.
- **Mathematical Expression Recognition:** Integrating specialized LaTeX equation recognizers (such as Mathpix or LaTeX-OCR) to convert handwritten equations into clean MathJax/LaTeX code.
- **Document Layout Analysis (LayoutLMv3):** Implementing deep learning semantic segmentation to automatically distinguish headings, lists, tables, diagrams, and code snippets on notebook pages.

## 2. Advanced NLP & Semantic Search
- **Vector Search (Embeddings):** Augmenting SQLite full-text search with embedding models (e.g. Sentence-BERT) and a local vector index (FAISS or ChromaDB) to enable conceptual similarity querying (e.g., querying "memory leak" returns notes discussing "garbage collection" even if the exact phrase is absent).
- **Automated AI Summaries:** Generating revision flashcards, bulleted key takeaways, and practice quiz questions from saved notes using quantized local LLMs (e.g., LLaMA-CPP).

## 3. Platform & Ecosystem Expansions
- **Progressive Web App (PWA) & Mobile Camera Integration:** Adding a Service Worker and manifest to allow offline caching on mobile devices with direct camera shutter integration.
- **Selective Cloud Sync & Encryption:** Providing optional end-to-end encrypted backup (AES-256-GCM) to student Google Drive or personal cloud buckets while preserving local offline control.
- **Collaborative Note Sharing:** Enabling peer-to-peer study group note sharing via exportable bundle files or shareable read-only links.
