/**
 * SmartNotes — Review & Edit Note Module
 * Streamlined: Side-by-side verification, editing, and saving.
 */

let currentZoom = 1.0;
let cachedOcrData = null;

document.addEventListener('DOMContentLoaded', () => {
  // Load cached review data from sessionStorage
  const cachedJson = sessionStorage.getItem('smartnotes_current_review');
  if (cachedJson) {
    try {
      const data = JSON.parse(cachedJson);
      cachedOcrData = data;
      populateReviewData(data);
    } catch (e) {
      console.error('Failed to parse cached review data', e);
    }
  }

  updateWordCount();
});

function populateReviewData(data) {
  const ocr = data.ocr || {};

  // 1. Textarea Content
  const textEl = document.getElementById('extractedText');
  if (textEl && ocr.text) {
    textEl.value = ocr.text;
    updateWordCount();
  }

  // 2. Title and metadata suggestion
  const titleInput = document.getElementById('noteTitle');
  if (titleInput && !titleInput.value) {
    if (ocr.suggestions && ocr.suggestions.title_hint) {
      titleInput.value = ocr.suggestions.title_hint;
    } else {
      titleInput.value = 'Notebook Note';
    }
  }

  const subjectSelect = document.getElementById('noteSubject');
  if (subjectSelect && ocr.suggestions && ocr.suggestions.suggested_subject) {
    for (let opt of subjectSelect.options) {
      if (opt.value.toLowerCase() === ocr.suggestions.suggested_subject.toLowerCase()) {
        subjectSelect.value = opt.value;
        break;
      }
    }
  }

  const topicInput = document.getElementById('noteTopic');
  if (topicInput && !topicInput.value && ocr.suggestions && ocr.suggestions.suggested_topic) {
    topicInput.value = ocr.suggestions.suggested_topic;
  }

  const confInput = document.getElementById('ocrConfidenceVal');
  if (confInput && ocr.confidence) {
    confInput.value = ocr.confidence;
  }

  // 3. Engine Badge
  const badgeText = document.getElementById('engineBadgeText');
  if (badgeText && ocr.engine_used) {
    badgeText.textContent = ocr.engine_used;
  }
}

async function triggerAiPolish() {
  const textEl = document.getElementById('extractedText');
  const polishBtn = document.getElementById('polishBtn');
  const statusEl = document.getElementById('polishStatus');
  const badgeText = document.getElementById('engineBadgeText');

  if (!textEl) return;
  const currentText = textEl.value.trim();
  if (!currentText) {
    showToast('No text available to polish.', 'warning');
    return;
  }

  if (polishBtn) {
    polishBtn.disabled = true;
    polishBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Polishing...';
  }
  if (statusEl) {
    statusEl.style.display = 'block';
    statusEl.style.color = '#6366f1';
    statusEl.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles fa-spin"></i> LLM is polishing handwriting errors and formatting sentences...';
  }

  try {
    const resp = await fetch('/notes/polish-text', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: currentText })
    });
    const result = await resp.json();

    if (result.success && result.text) {
      textEl.value = result.text;
      updateWordCount();
      if (badgeText) badgeText.textContent = 'AI Polished';
      if (statusEl) {
        statusEl.style.color = '#059669';
        statusEl.innerHTML = '<i class="fa-solid fa-circle-check"></i> Text polished and sentences formatted!';
        setTimeout(() => { statusEl.style.display = 'none'; }, 4000);
      }
      showToast('Text polished with AI!', 'success');
    } else {
      if (statusEl) {
        statusEl.style.color = '#dc2626';
        statusEl.innerHTML = `<i class="fa-solid fa-circle-xmark"></i> ${result.error || 'Failed to polish text'}`;
      }
      showToast(result.error || 'Failed to polish text', 'error');
    }
  } catch (err) {
    if (statusEl) {
      statusEl.style.color = '#dc2626';
      statusEl.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> Network error: ${err.message}`;
    }
    showToast('Network error during AI polish', 'error');
  } finally {
    if (polishBtn) {
      polishBtn.disabled = false;
      polishBtn.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles"></i> AI Polish';
    }
  }
}

function updateWordCount() {
  const textEl = document.getElementById('extractedText');
  const countEl = document.getElementById('editorWordCount');
  if (textEl && countEl) {
    const words = textEl.value.trim().split(/\s+/).filter(w => w.length > 0);
    countEl.textContent = `${words.length} words`;
  }
}

// Image switching & zoom
function switchImageView(type) {
  const img = document.getElementById('reviewImageDisplay');
  const origBtn = document.getElementById('viewOrigBtn');
  const procBtn = document.getElementById('viewProcBtn');
  const label = document.getElementById('currentViewLabel');

  if (!img) return;

  const upload = cachedOcrData ? cachedOcrData.upload : null;
  if (!upload) return;

  if (type === 'orig') {
    img.src = upload.original_url;
    if (origBtn) origBtn.style.background = 'white';
    if (procBtn) procBtn.style.background = 'transparent';
    if (label) label.textContent = 'Viewing: Original';
  } else {
    img.src = upload.processed_url || upload.original_url;
    if (procBtn) procBtn.style.background = 'white';
    if (origBtn) origBtn.style.background = 'transparent';
    if (label) label.textContent = 'Viewing: Enhanced';
  }
}

function zoomImage(factor) {
  currentZoom *= factor;
  currentZoom = Math.min(3.0, Math.max(0.6, currentZoom));
  const img = document.getElementById('reviewImageDisplay');
  if (img) img.style.transform = `scale(${currentZoom})`;
}

function resetZoom() {
  currentZoom = 1.0;
  const img = document.getElementById('reviewImageDisplay');
  if (img) img.style.transform = 'scale(1)';
}

function openFullscreenImage() {
  const img = document.getElementById('reviewImageDisplay');
  const modal = document.getElementById('imageFullscreenModal');
  const modalImg = document.getElementById('fullscreenImg');
  if (img && modal && modalImg) {
    modalImg.src = img.src;
    modal.classList.add('active');
  }
}

// Save Note to Database
function submitSaveNote() {
  const titleEl = document.getElementById('noteTitle');
  const textEl = document.getElementById('extractedText');
  const subjectEl = document.getElementById('noteSubject');
  const topicEl = document.getElementById('noteTopic');
  const origPathEl = document.getElementById('origImagePath');
  const procPathEl = document.getElementById('procImagePath');
  const confEl = document.getElementById('ocrConfidenceVal');

  const title = titleEl ? titleEl.value.trim() : '';
  const text = textEl ? textEl.value.trim() : '';
  const subject = subjectEl ? subjectEl.value.trim() : 'Other';
  const topic = topicEl ? topicEl.value.trim() : '';
  const origPath = origPathEl ? origPathEl.value : '';
  const procPath = procPathEl ? procPathEl.value : '';
  const confidence = confEl ? parseFloat(confEl.value || '85.0') : 85.0;

  if (!title) {
    showToast('Please enter a note title.', 'warning');
    if (titleEl) titleEl.focus();
    return;
  }

  if (!text) {
    showToast('Note content cannot be empty.', 'warning');
    if (textEl) textEl.focus();
    return;
  }

  const submitBtn = document.getElementById('saveNoteSubmitBtn');
  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Saving...';
  }

  const payload = {
    title: title,
    subject: subject,
    topic: topic,
    extracted_text: text,
    original_image_path: origPath,
    processed_image_path: procPath,
    ocr_confidence: confidence,
    tags: []
  };

  fetch('/notes/save', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })
  .then(res => res.json())
  .then(data => {
    if (data.success) {
      sessionStorage.removeItem('smartnotes_current_review');
      showToast('Note saved!', 'success');
      setTimeout(() => {
        window.location.href = data.redirect_url || '/dashboard';
      }, 350);
    } else {
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.innerHTML = '<i class="fa-solid fa-floppy-disk"></i> Save to My Notes';
      }
      showToast(data.error || 'Failed to save note.', 'error');
    }
  })
  .catch(err => {
    console.error(err);
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.innerHTML = '<i class="fa-solid fa-floppy-disk"></i> Save to My Notes';
    }
    showToast('Network error while saving.', 'error');
  });
}
