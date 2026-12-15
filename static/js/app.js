/**
 * SmartNotes — Master Client JavaScript
 * Handles navigation, mobile drawer, dropdowns, toasts, and confirmation modals.
 */

// Mobile Sidebar Toggle
document.addEventListener('DOMContentLoaded', () => {
  const menuBtn = document.getElementById('mobileMenuToggle');
  const sidebar = document.getElementById('appSidebar');

  if (menuBtn && sidebar) {
    menuBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      sidebar.classList.toggle('mobile-open');
    });

    document.addEventListener('click', (e) => {
      if (sidebar.classList.contains('mobile-open') && !sidebar.contains(e.target) && e.target !== menuBtn) {
        sidebar.classList.remove('mobile-open');
      }
    });
  }

  // Auto-dismiss alert banners after 5 seconds
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(alert => {
    setTimeout(() => {
      alert.style.transition = 'opacity 0.4s ease';
      alert.style.opacity = '0';
      setTimeout(() => alert.remove(), 400);
    }, 6000);
  });
});

// Dropdown Menu Toggler
function toggleDropdown(button, event) {
  event.stopPropagation();
  const dropdown = button.closest('.dropdown');
  if (!dropdown) return;
  
  const menu = dropdown.querySelector('.dropdown-menu');
  if (!menu) return;

  // Close all other open dropdowns first
  document.querySelectorAll('.dropdown-menu').forEach(m => {
    if (m !== menu) m.style.display = 'none';
  });

  const isVisible = menu.style.display === 'block';
  menu.style.display = isVisible ? 'none' : 'block';
}

// Close dropdowns on outside click
document.addEventListener('click', () => {
  document.querySelectorAll('.dropdown-menu').forEach(m => {
    m.style.display = 'none';
  });
});

// Global Toast Notification Helper
function showToast(message, type = 'info', duration = 4000) {
  const container = document.getElementById('toastContainer');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = 'toast';
  
  let icon = 'fa-circle-info';
  if (type === 'success') icon = 'fa-circle-check';
  if (type === 'warning') icon = 'fa-triangle-exclamation';
  if (type === 'error') icon = 'fa-circle-xmark';

  toast.innerHTML = `
    <i class="fa-solid ${icon}" style="color: ${type === 'success' ? '#10b981' : (type === 'warning' ? '#f59e0b' : '#38bdf8')}"></i>
    <span>${message}</span>
  `;

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(10px)';
    setTimeout(() => toast.remove(), 350);
  }, duration);
}

// Global Confirmation Modal for Deletion
let activeDeleteNoteId = null;

function confirmDeleteNote(noteId, title) {
  activeDeleteNoteId = noteId;
  const modal = document.getElementById('confirmationModal');
  const titleEl = document.getElementById('modalTitle');
  const msgEl = document.getElementById('modalMessage');
  const confirmBtn = document.getElementById('modalConfirmBtn');

  if (!modal) return;

  titleEl.textContent = 'Delete Note?';
  msgEl.innerHTML = `Are you sure you want to permanently delete <b>"${title}"</b>?<br><span style="color: var(--error-accent); font-size: 0.85rem; margin-top: 6px; display: inline-block;">This action cannot be undone.</span>`;
  
  modal.classList.add('active');

  confirmBtn.onclick = () => {
    modal.classList.remove('active');
    const form = document.getElementById('globalDeleteForm');
    if (form) {
      form.action = `/notes/${activeDeleteNoteId}/delete`;
      form.submit();
    }
  };

  const closeBtn = document.getElementById('modalCloseBtn');
  const cancelBtn = document.getElementById('modalCancelBtn');
  if (closeBtn) closeBtn.onclick = () => modal.classList.remove('active');
  if (cancelBtn) cancelBtn.onclick = () => modal.classList.remove('active');
}
