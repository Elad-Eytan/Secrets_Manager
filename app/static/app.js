/* Main Application JavaScript */

// Toast notification utility
function showToast(message, type = 'info', duration = 3000) {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.body.appendChild(alertDiv);

    // Auto-dismiss
    if (duration > 0) {
        setTimeout(() => {
            alertDiv.remove();
        }, duration);
    }

    return alertDiv;
}

// Copy to clipboard with feedback
function copyToClipboard(text, feedbackElement = null) {
    navigator.clipboard.writeText(text).then(() => {
        showToast('Copied to clipboard!', 'success', 2000);
        if (feedbackElement) {
            const originalText = feedbackElement.innerHTML;
            feedbackElement.innerHTML = '<i class="bi bi-check"></i> Copied';
            setTimeout(() => {
                feedbackElement.innerHTML = originalText;
            }, 2000);
        }
    }).catch(() => {
        showToast('Failed to copy', 'danger');
    });
}

// Toggle password visibility
function setupPasswordToggle(inputSelector, toggleSelector) {
    const input = document.querySelector(inputSelector);
    const toggle = document.querySelector(toggleSelector);

    if (!input || !toggle) return;

    toggle.addEventListener('click', function() {
        if (input.type === 'password') {
            input.type = 'text';
            this.innerHTML = '<i class="bi bi-eye-slash"></i>';
        } else {
            input.type = 'password';
            this.innerHTML = '<i class="bi bi-eye"></i>';
        }
    });
}

// Format timestamp
function formatTime(isoString) {
    const date = new Date(isoString);
    return date.toLocaleString();
}

// Format relative time (e.g., "2 hours ago")
function formatRelativeTime(isoString) {
    const date = new Date(isoString);
    const now = new Date();
    const seconds = Math.floor((now - date) / 1000);

    if (seconds < 60) return 'just now';
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
    if (seconds < 604800) return `${Math.floor(seconds / 86400)}d ago`;
    
    return date.toLocaleDateString();
}

// API request helper
async function apiRequest(endpoint, options = {}) {
    const defaultOptions = {
        method: 'GET',
        headers: {
            'Content-Type': 'application/json',
            'X-Requested-With': 'XMLHttpRequest'
        }
    };

    const config = { ...defaultOptions, ...options };

    try {
        const response = await fetch(endpoint, config);

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.message || `HTTP ${response.status}`);
        }

        return await response.json();
    } catch (error) {
        showToast(`Error: ${error.message}`, 'danger');
        throw error;
    }
}

// Debounce utility
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Search/Filter functionality
function setupSearch(inputSelector, itemsSelector, searchFunction) {
    const input = document.querySelector(inputSelector);
    if (!input) return;

    input.addEventListener('keyup', debounce(function() {
        const query = this.value.toLowerCase();
        const items = document.querySelectorAll(itemsSelector);

        items.forEach(item => {
            const isVisible = searchFunction ? searchFunction(item, query) : item.textContent.toLowerCase().includes(query);
            item.style.display = isVisible ? '' : 'none';
        });
    }, 300));
}

// Form validation
function validateForm(formSelector) {
    const form = document.querySelector(formSelector);
    if (!form) return true;

    // Bootstrap validation
    if (!form.checkValidity()) {
        event.preventDefault();
        event.stopPropagation();
    }

    form.classList.add('was-validated');
    return form.checkValidity();
}

// Initialize all tooltips and popovers
document.addEventListener('DOMContentLoaded', function() {
    // Bootstrap tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));

    // Setup password toggles
    const passwordToggles = document.querySelectorAll('.password-toggle');
    passwordToggles.forEach(toggle => {
        toggle.addEventListener('click', function() {
            const input = this.previousElementSibling;
            if (input && (input.type === 'password' || input.type === 'text')) {
                if (input.type === 'password') {
                    input.type = 'text';
                    this.innerHTML = '<i class="bi bi-eye-slash"></i>';
                } else {
                    input.type = 'password';
                    this.innerHTML = '<i class="bi bi-eye"></i>';
                }
            }
        });
    });

    // Setup copy buttons
    const copyButtons = document.querySelectorAll('[data-copy]');
    copyButtons.forEach(btn => {
        btn.addEventListener('click', function() {
            const text = this.dataset.copy;
            copyToClipboard(text, this);
        });
    });
});

// Export for use in other scripts
window.SecretsApp = {
    showToast,
    copyToClipboard,
    setupPasswordToggle,
    formatTime,
    formatRelativeTime,
    apiRequest,
    debounce,
    setupSearch,
    validateForm
};
