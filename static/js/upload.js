/**
 * SmartNotes — Upload & Image Analysis Client Module
 * Streamlined: Drag & drop, rotate, auto-crop, enhancement, and OCR extraction.
 */

let currentUploadData = null;
let currentPrepMode = 'notebook';
let isAutoCropActive = false;

document.addEventListener('DOMContentLoaded', () => {
  const dropzone = document.getElementById('dropzoneArea');
  const fileInput = document.getElementById('fileInput');

  if (dropzone && fileInput) {
    // Drag & Drop events
    ['dragenter', 'dragover'].forEach(eventName => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.add('drag-active');
      });
    });

    ['dragleave', 'drop'].forEach(eventName => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.remove('drag-active');
      });
    });

    dropzone.addEventListener('drop', (e) => {
      const dt = e.dataTransfer;
      const files = dt.files;
      if (files && files.length > 0) {
        validateAndUpload(files[0]);
      }
    });

    fileInput.addEventListener('change', (e) => {
      if (e.target.files && e.target.files.length > 0) {
        validateAndUpload(e.target.files[0]);
      }
    });
  }
});

function validateAndUpload(file) {
  const validTypes = ['image/jpeg', 'image/png', 'image/jpg'];
  if (!validTypes.includes(file.type) && !file.name.match(/\.(jpg|jpeg|png)$/i)) {
    showToast('Unsupported file format. Please upload JPG, JPEG, or PNG.', 'error');
    return;
  }

  // 10 MB limit
  const maxBytes = 10 * 1024 * 1024;
  if (file.size > maxBytes) {
    showToast('File is too large. Maximum size is 10 MB.', 'error');
    return;
  }

  uploadFileToServer(file);
}

function uploadFileToServer(file) {
  const uploadCard = document.getElementById('uploadCard');
  const progressCard = document.getElementById('uploadProgressCard');
  const resultCard = document.getElementById('qualityResultCard');
  const progressBar = document.getElementById('uploadProgressBar');

  uploadCard.style.display = 'none';
  resultCard.style.display = 'none';
  progressCard.style.display = 'block';
  progressBar.style.width = '45%';

  const formData = new FormData();
  formData.append('image', file);

  fetch('/notes/upload-image', {
    method: 'POST',
    body: formData
  })
  .then(res => res.json())
  .then(data => {
    progressBar.style.width = '100%';
    setTimeout(() => {
      progressCard.style.display = 'none';
      if (data.success) {
        currentUploadData = data;
        renderQualityAnalysis(data);
      } else {
        uploadCard.style.display = 'block';
        showToast(data.error || 'Failed to upload image.', 'error');
      }
    }, 300);
  })
  .catch(err => {
    progressCard.style.display = 'none';
    uploadCard.style.display = 'block';
    showToast('Error uploading file. Please try again.', 'error');
    console.error(err);
  });
}

function renderQualityAnalysis(data) {
  const resultCard = document.getElementById('qualityResultCard');
  const previewImg = document.getElementById('previewImage');

  if (previewImg) {
    previewImg.src = data.processed_url || data.original_url;
  }

  const feedback = document.getElementById('prepStepsFeedback');
  if (feedback && data.preprocessing && data.preprocessing.steps_applied) {
    feedback.textContent = `Applied: ${data.preprocessing.steps_applied.join(' • ')}`;
  }

  resultCard.style.display = 'block';
}

function updatePreprocessingMode(mode) {
  if (!currentUploadData) return;
  currentPrepMode = mode;

  const feedback = document.getElementById('prepStepsFeedback');
  if (feedback) feedback.textContent = 'Updating image enhancement...';

  fetch('/notes/preprocess', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      original_path: currentUploadData.original_path,
      mode: mode,
      auto_crop: isAutoCropActive
    })
  })
  .then(res => res.json())
  .then(data => {
    if (data.success) {
      currentUploadData.processed_path = data.processed_path;
      currentUploadData.processed_url = data.processed_url;
      const previewImg = document.getElementById('previewImage');
      if (previewImg) previewImg.src = data.processed_url;
      if (feedback) feedback.textContent = `Applied: ${data.preprocessing.steps_applied.join(' • ')}`;
      showToast('Enhanced image updated', 'success');
    } else {
      showToast(data.error || 'Failed to reprocess image', 'error');
    }
  })
  .catch(err => {
    console.error(err);
    showToast('Preprocessing error', 'error');
  });
}

function rotateUploadImage(direction) {
  if (!currentUploadData) return;

  const feedback = document.getElementById('prepStepsFeedback');
  if (feedback) feedback.textContent = 'Rotating image...';

  fetch('/notes/rotate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      original_path: currentUploadData.original_path,
      processed_path: currentUploadData.processed_path,
      direction: direction,
      mode: currentPrepMode
    })
  })
  .then(res => res.json())
  .then(data => {
    if (data.success) {
      currentUploadData.original_url = data.original_url;
      currentUploadData.processed_url = data.processed_url;
      currentUploadData.quality = data.quality;
      currentUploadData.preprocessing = data.preprocessing;

      const previewImg = document.getElementById('previewImage');
      if (previewImg) previewImg.src = data.processed_url;
      renderQualityAnalysis(currentUploadData);
      showToast('Image rotated', 'success');
    } else {
      showToast(data.error || 'Failed to rotate image', 'error');
    }
  })
  .catch(err => {
    console.error(err);
    showToast('Error rotating image', 'error');
  });
}

function toggleAutoCrop() {
  if (!currentUploadData) return;
  isAutoCropActive = !isAutoCropActive;
  
  const autoCropBtn = document.getElementById('autoCropBtn');
  const autoCropText = document.getElementById('autoCropText');
  if (isAutoCropActive) {
    if (autoCropBtn) {
      autoCropBtn.classList.remove('btn-secondary');
      autoCropBtn.classList.add('btn-primary');
    }
    if (autoCropText) autoCropText.textContent = 'Crop Active (Click to reset)';
  } else {
    if (autoCropBtn) {
      autoCropBtn.classList.remove('btn-primary');
      autoCropBtn.classList.add('btn-secondary');
    }
    if (autoCropText) autoCropText.textContent = 'Crop Margins';
  }

  updatePreprocessingMode(currentPrepMode);
}

function resetUpload() {
  currentUploadData = null;
  document.getElementById('qualityResultCard').style.display = 'none';
  document.getElementById('uploadCard').style.display = 'block';
  document.getElementById('fileInput').value = '';
}

function toggleEngineOptions(engine) {
  const keyContainer = document.getElementById('quickApiKeyContainer');
  if (!keyContainer) return;
  const isConnected = keyContainer.getAttribute('data-connected') === 'true';
  if (engine === 'gemini') {
    keyContainer.style.display = isConnected ? 'none' : 'block';
  } else {
    keyContainer.style.display = 'none';
  }
}

function runOcrExtraction() {
  if (!currentUploadData) return;

  const resultCard = document.getElementById('qualityResultCard');
  const ocrCard = document.getElementById('ocrProcessingCard');
  const ocrBar = document.getElementById('ocrProgressBar');
  const stepTitle = document.getElementById('ocrStepTitle');
  const stepSubtitle = document.getElementById('ocrStepSubtitle');

  resultCard.style.display = 'none';
  ocrCard.style.display = 'block';
  ocrBar.style.width = '45%';

  // Read selected engine and optional API key
  const engineRadio = document.querySelector('input[name="extractionEngine"]:checked');
  const preferredEngine = engineRadio ? engineRadio.value : 'auto';
  const quickKeyInput = document.getElementById('quickGeminiKey');
  const apiKey = quickKeyInput ? quickKeyInput.value.trim() : '';

  if (preferredEngine === 'gemini') {
    stepTitle.innerHTML = '<i class="fa-solid fa-brain" style="color: #6366f1;"></i> AI Vision Transcribing...';
    stepSubtitle.textContent = 'Gemini AI is reading notebook handwriting, code syntax, and sentences.';
  } else {
    stepTitle.innerHTML = '<i class="fa-solid fa-file-lines"></i> Extracting handwriting...';
    stepSubtitle.textContent = 'Reading notebook text with local deep learning OCR.';
  }

  fetch('/notes/process-ocr', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      image_path: currentUploadData.processed_path || currentUploadData.original_path,
      original_path: currentUploadData.original_path,
      preferred_engine: preferredEngine,
      api_key: apiKey,
      language: 'en'
    })
  })
  .then(res => res.json())
  .then(data => {
    if (data.success) {
      ocrBar.style.width = '100%';
      stepTitle.textContent = 'Notes extracted successfully!';
      stepSubtitle.textContent = 'Opening review studio...';

      // Store result for review page
      const payload = {
        ocr: data,
        upload: currentUploadData
      };
      sessionStorage.setItem('smartnotes_current_review', JSON.stringify(payload));

      setTimeout(() => {
        const query = new URLSearchParams({
          orig_url: currentUploadData.original_url,
          proc_url: currentUploadData.processed_url,
          orig_path: currentUploadData.original_path,
          proc_path: currentUploadData.processed_path
        }).toString();
        window.location.href = `/review?${query}`;
      }, 400);

    } else {
      ocrCard.style.display = 'none';
      resultCard.style.display = 'block';
      showToast(data.error || 'Could not detect readable handwriting. Try rotating or adjusting contrast.', 'error');
    }
  })
  .catch(err => {
    ocrCard.style.display = 'none';
    resultCard.style.display = 'block';
    showToast('Failed to complete OCR extraction.', 'error');
    console.error(err);
  });
}

