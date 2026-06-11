/**
 * ArtisanBazaar – Global JavaScript
 * Handles: HTMX hooks, toast notifications, image gallery helpers,
 *           cart badge updates, Alpine.js component factories.
 */

/* =====================================================================
   1. HTMX Global Hooks
   ===================================================================== */

// Inject CSRF token into every HTMX request
document.addEventListener('htmx:configRequest', (evt) => {
  const csrf = document.querySelector('meta[name="csrf-token"]');
  if (csrf) evt.detail.headers['X-CSRFToken'] = csrf.content;
});

// Update cart badge count from response header
document.addEventListener('htmx:afterRequest', (evt) => {
  const cartCount = evt.detail.xhr.getResponseHeader('X-Cart-Count');
  if (cartCount !== null) {
    document.querySelectorAll('.cart-badge').forEach((el) => {
      const count = parseInt(cartCount, 10);
      el.textContent = count;
      el.classList.toggle('hidden', count === 0);
    });
  }
});

// Show toast on HTMX response HX-Toast header
document.addEventListener('htmx:afterRequest', (evt) => {
  const toastMsg = evt.detail.xhr.getResponseHeader('HX-Toast');
  if (toastMsg) showToast(decodeURIComponent(toastMsg));
});

// Handle HTMX errors gracefully
document.addEventListener('htmx:responseError', (evt) => {
  const status = evt.detail.xhr.status;
  if (status === 429) {
    showToast('Too many requests. Please slow down.', 'warning');
  } else if (status >= 500) {
    showToast('Something went wrong. Please try again.', 'error');
  }
});

/* =====================================================================
   2. Toast Notification System
   ===================================================================== */

/**
 * Show a toast notification.
 * @param {string} message
 * @param {'success'|'error'|'warning'|'info'} type
 * @param {number} duration  milliseconds before auto-dismiss
 */
function showToast(message, type = 'success', duration = 3500) {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const colors = {
    success: 'bg-green-600',
    error:   'bg-red-600',
    warning: 'bg-amber-500',
    info:    'bg-blue-600',
  };

  const icons = {
    success: '<path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/>',
    error:   '<path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>',
    warning: '<path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>',
    info:    '<path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clip-rule="evenodd"/>',
  };

  const toast = document.createElement('div');
  toast.className = `toast flex items-center gap-3 px-4 py-3 rounded-xl shadow-lg text-white text-sm font-medium
                     ${colors[type] || colors.success}
                     transform translate-x-full opacity-0 transition-all duration-300`;
  toast.innerHTML = `
    <svg class="w-5 h-5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">${icons[type] || icons.success}</svg>
    <span class="flex-1">${message}</span>
    <button onclick="this.closest('.toast').remove()" class="ml-2 opacity-70 hover:opacity-100 text-lg leading-none">&times;</button>
  `;

  container.appendChild(toast);

  // Animate in
  requestAnimationFrame(() => {
    requestAnimationFrame(() => {
      toast.classList.remove('translate-x-full', 'opacity-0');
    });
  });

  // Auto-dismiss
  setTimeout(() => {
    toast.classList.add('translate-x-full', 'opacity-0');
    toast.addEventListener('transitionend', () => toast.remove(), { once: true });
  }, duration);
}

// Expose globally so Django templates can call showToast()
window.showToast = showToast;

/* =====================================================================
   3. Image Gallery (Product Detail)
   Registered as Alpine.js data component via Alpine.data()
   ===================================================================== */
document.addEventListener('alpine:init', () => {
  Alpine.data('productGallery', (images = []) => ({
    images,
    activeIndex: 0,
    zoomed: false,

    get activeImage() {
      return this.images[this.activeIndex] || null;
    },

    select(index) {
      this.activeIndex = Math.max(0, Math.min(index, this.images.length - 1));
    },

    next() {
      this.activeIndex = (this.activeIndex + 1) % this.images.length;
    },

    prev() {
      this.activeIndex = (this.activeIndex - 1 + this.images.length) % this.images.length;
    },

    handleKeydown(event) {
      if (event.key === 'ArrowRight') this.next();
      if (event.key === 'ArrowLeft') this.prev();
      if (event.key === 'Escape') this.zoomed = false;
    },
  }));

  /* ----------------------------------------------------------------
     Quantity Stepper component
  ---------------------------------------------------------------- */
  Alpine.data('qtyStepper', (initial = 1, max = 99, min = 1) => ({
    qty: initial,
    max,
    min,

    increment() {
      if (this.qty < this.max) this.qty++;
    },

    decrement() {
      if (this.qty > this.min) this.qty--;
    },

    clamp() {
      this.qty = Math.max(this.min, Math.min(this.max, parseInt(this.qty) || this.min));
    },
  }));

  /* ----------------------------------------------------------------
     Product Detail page state (variant selection, sticky bar)
  ---------------------------------------------------------------- */
  Alpine.data('productDetail', () => ({
    selectedVariantId: null,
    addingToCart: false,

    selectVariant(id) {
      this.selectedVariantId = id;
    },

    async addToCart(productId, formEl) {
      this.addingToCart = true;
      try {
        const fd = new FormData(formEl);
        const resp = await fetch('/cart/add/', {
          method: 'POST',
          headers: {
            'X-CSRFToken': document.querySelector('meta[name="csrf-token"]').content,
            'HX-Request': 'true',
          },
          body: fd,
        });
        if (resp.ok) {
          const cartCount = resp.headers.get('X-Cart-Count');
          if (cartCount) {
            document.querySelectorAll('.cart-badge').forEach((el) => {
              const n = parseInt(cartCount, 10);
              el.textContent = n;
              el.classList.toggle('hidden', n === 0);
            });
          }
          showToast('Added to cart!');
        } else {
          showToast('Could not add to cart.', 'error');
        }
      } catch {
        showToast('Network error. Please try again.', 'error');
      } finally {
        this.addingToCart = false;
      }
    },
  }));
});

/* =====================================================================
   4. Mobile Filter Sheet (dispatched from category page)
   ===================================================================== */
document.addEventListener('open-filter-sheet', () => {
  const sheet = document.getElementById('mobile-filter-sheet');
  if (sheet) {
    sheet.classList.remove('hidden');
    document.body.classList.add('overflow-hidden');
  }
});

document.addEventListener('close-filter-sheet', () => {
  const sheet = document.getElementById('mobile-filter-sheet');
  if (sheet) {
    sheet.classList.add('hidden');
    document.body.classList.remove('overflow-hidden');
  }
});

/* =====================================================================
   5. Lazy-load images on scroll (IntersectionObserver)
   ===================================================================== */
if ('IntersectionObserver' in window) {
  const imgObserver = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        const img = entry.target;
        if (img.dataset.src) {
          img.src = img.dataset.src;
          img.removeAttribute('data-src');
        }
        imgObserver.unobserve(img);
      }
    });
  }, { rootMargin: '200px' });

  document.querySelectorAll('img[data-src]').forEach((img) => imgObserver.observe(img));
}

/* =====================================================================
   6. Smooth scroll for anchor links
   ===================================================================== */
document.querySelectorAll('a[href^="#"]').forEach((anchor) => {
  anchor.addEventListener('click', (e) => {
    const target = document.querySelector(anchor.getAttribute('href'));
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  });
});
