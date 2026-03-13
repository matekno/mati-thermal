'use strict';

const POLL_INTERVAL_MS = 500;

// Screens
const screens = {
  idle:       document.getElementById('screen-idle'),
  sending:    document.getElementById('screen-sending'),
  processing: document.getElementById('screen-processing'),
  printing:   document.getElementById('screen-printing'),
  done:       document.getElementById('screen-done'),
  error:      document.getElementById('screen-error'),
};

function showScreen(name) {
  Object.values(screens).forEach(s => s.classList.remove('active'));
  screens[name].classList.add('active');
}

// Elements
const fileCamera  = document.getElementById('file-camera');
const fileGallery = document.getElementById('file-gallery');
const btnCapture  = document.getElementById('btn-capture');
const btnGallery  = document.getElementById('btn-gallery');
const btnRetry    = document.getElementById('btn-retry');
const errorCode   = document.getElementById('error-code');
const errorMsg    = document.getElementById('error-msg');

let _pollTimer = null;

// ---------------------------------------------------------------------------
// Event listeners
// ---------------------------------------------------------------------------

btnCapture.addEventListener('click', () => fileCamera.click());
btnGallery.addEventListener('click', () => fileGallery.click());
btnRetry.addEventListener('click', resetToIdle);

fileCamera.addEventListener('change', () => {
  const file = fileCamera.files[0];
  if (!file) return;
  fileCamera.value = '';
  uploadPhoto(file);
});

fileGallery.addEventListener('change', () => {
  const file = fileGallery.files[0];
  if (!file) return;
  fileGallery.value = '';
  uploadPhoto(file);
});

// ---------------------------------------------------------------------------
// Upload
// ---------------------------------------------------------------------------

async function uploadPhoto(file) {
  showScreen('sending');

  const formData = new FormData();
  formData.append('photo', file);

  let jobId;
  try {
    const res = await fetch('/api/print', { method: 'POST', body: formData });
    const data = await res.json();

    if (!res.ok) {
      showError(data.error || 'E006', data.message || '');
      return;
    }
    jobId = data.job_id;
  } catch (err) {
    showError('E006', 'No se pudo conectar al servidor.');
    return;
  }

  showScreen('processing');
  pollStatus(jobId);
}

// ---------------------------------------------------------------------------
// Polling
// ---------------------------------------------------------------------------

function pollStatus(jobId) {
  clearTimeout(_pollTimer);

  _pollTimer = setTimeout(async () => {
    try {
      const res = await fetch(`/api/status/${jobId}`);
      const data = await res.json();

      switch (data.status) {
        case 'received':
        case 'processing':
          showScreen('processing');
          pollStatus(jobId);
          break;

        case 'printing':
          showScreen('printing');
          pollStatus(jobId);
          break;

        case 'done':
          showScreen('done');
          setTimeout(resetToIdle, 3000);
          break;

        case 'error':
          showError(data.error_code || 'E006', data.message || '');
          break;

        default:
          pollStatus(jobId);
      }
    } catch (_) {
      // Red intermitente - reintentar
      pollStatus(jobId);
    }
  }, POLL_INTERVAL_MS);
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function showError(code, message) {
  errorCode.textContent = code;
  errorMsg.textContent  = message;
  showScreen('error');
}

function resetToIdle() {
  clearTimeout(_pollTimer);
  showScreen('idle');
}

// Arrancar en idle
showScreen('idle');
