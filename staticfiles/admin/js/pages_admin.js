/* Pages Admin Enhancement JavaScript - Material Design 3 */

'use strict';

document.addEventListener('DOMContentLoaded', function() {
    // Initialize all features
    initializeFormValidation();
    initializeTooltips();
    initializeWordCounter();
    initializeContentPreview();
    initializeActionButtons();
    initializeKeyboardShortcuts();
    initializeSearchHighlight();
});

/**
 * Form Validation System
 */
function initializeFormValidation() {
    const form = document.querySelector('.admin-form form');
    if (!form) return;

    const titleField = form.querySelector('[name="title"]');

    // Title validation
    if (titleField) {
        titleField.addEventListener('blur', function() {
            validatePageTitle(this);
        });
        
        titleField.addEventListener('input', debounce(function() {
            validatePageTitle(this, true);
        }, 300));
    }

    // Form submission
    form.addEventListener('submit', function(e) {
        if (titleField && !validatePageTitle(titleField)) {
            e.preventDefault();
            showError('Please fix the validation errors');
        }
    });
}

/**
 * Validate page title
 */
function validatePageTitle(element, liveValidation = false) {
    const value = element.value.trim();
    const container = element.closest('.form-row') || element.parentElement;
    let errorMsg = container.querySelector('.validation-error');

    if (!value) {
        if (!errorMsg) {
            errorMsg = document.createElement('div');
            errorMsg.className = 'validation-error';
            container.appendChild(errorMsg);
        }
        errorMsg.textContent = '⚠️ Page title is required';
        element.style.borderColor = '#F44336';
        return false;
    }

    if (value.length < 3) {
        if (!errorMsg) {
            errorMsg = document.createElement('div');
            errorMsg.className = 'validation-error';
            container.appendChild(errorMsg);
        }
        errorMsg.textContent = '⚠️ Title must be at least 3 characters';
        element.style.borderColor = '#F44336';
        return false;
    }

    if (value.length > 200) {
        if (!errorMsg) {
            errorMsg = document.createElement('div');
            errorMsg.className = 'validation-error';
            container.appendChild(errorMsg);
        }
        errorMsg.textContent = '⚠️ Title must not exceed 200 characters';
        element.style.borderColor = '#F44336';
        return false;
    }

    // Valid
    if (liveValidation) {
        element.style.borderColor = '#4CAF50';
        if (errorMsg) errorMsg.remove();
    } else {
        element.style.borderColor = '';
        if (errorMsg) errorMsg.remove();
    }

    return true;
}

/**
 * Real-time word and character counter
 */
function initializeWordCounter() {
    const contentFields = document.querySelectorAll('[name="content"]');
    
    contentFields.forEach(field => {
        // Create counter display
        const counterContainer = document.createElement('div');
        counterContainer.className = 'word-counter-display';
        counterContainer.style.cssText = `
            margin-top: 8px;
            font-size: 12px;
            color: #757575;
            font-family: monospace;
        `;
        
        field.parentElement.appendChild(counterContainer);
        
        // Update counter on input
        field.addEventListener('input', debounce(function() {
            updateWordCounter(this, counterContainer);
        }, 300));
        
        // Initial count
        updateWordCounter(field, counterContainer);
    });
}

/**
 * Update word counter display
 */
function updateWordCounter(field, counterContainer) {
    // Get text content (remove HTML tags)
    let text = field.value || '';
    text = text.replace(/<[^>]+>/g, '');
    
    const words = text.trim().split(/\s+/).filter(w => w.length > 0).length;
    const chars = text.length;
    const paragraphs = text.split(/\n\n+/).filter(p => p.trim().length > 0).length;
    
    let wordColor = '#757575';
    if (words > 1000) wordColor = '#4CAF50';
    else if (words > 500) wordColor = '#2196F3';
    
    counterContainer.innerHTML = `
        <strong style="color: ${wordColor};">📊 ${words} words</strong> • 
        <span>${chars} characters</span> • 
        <span>${Math.max(1, paragraphs)} paragraph(s)</span>
    `;
}

/**
 * Content preview functionality
 */
function initializeContentPreview() {
    const contentFields = document.querySelectorAll('[name="content"]');
    
    contentFields.forEach(field => {
        // Create preview button
        const previewBtn = document.createElement('button');
        previewBtn.type = 'button';
        previewBtn.textContent = '👁️ Preview';
        previewBtn.className = 'content-preview-btn';
        previewBtn.style.cssText = `
            background: linear-gradient(135deg, #1976D2 0%, #42A5F5 100%);
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            font-weight: 600;
            cursor: pointer;
            margin-top: 8px;
            transition: all 0.3s ease;
        `;
        
        field.parentElement.appendChild(previewBtn);
        
        previewBtn.addEventListener('click', function(e) {
            e.preventDefault();
            showContentPreview(field.value);
        });
        
        previewBtn.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px)';
            this.style.boxShadow = '0 8px 16px rgba(0,0,0,0.2)';
        });
        
        previewBtn.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
            this.style.boxShadow = 'none';
        });
    });
}

/**
 * Show content preview in modal
 */
function showContentPreview(content) {
    // Create modal
    const modal = document.createElement('div');
    modal.id = 'preview-modal';
    modal.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0, 0, 0, 0.5);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 10000;
    `;
    
    const modalContent = document.createElement('div');
    modalContent.style.cssText = `
        background: white;
        border-radius: 8px;
        padding: 24px;
        max-width: 800px;
        max-height: 80vh;
        overflow-y: auto;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        animation: slideIn 0.3s ease-out;
    `;
    
    modalContent.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
            <h2 style="color: #1976D2; margin: 0;">📋 Content Preview</h2>
            <button id="close-preview" style="background: none; border: none; font-size: 24px; cursor: pointer;">✕</button>
        </div>
        <div style="border: 1px solid #E0E0E0; border-radius: 6px; padding: 16px; background: #FAFAFA;">
            ${content}
        </div>
    `;
    
    modal.appendChild(modalContent);
    document.body.appendChild(modal);
    
    // Close button
    modal.querySelector('#close-preview').addEventListener('click', function() {
        modal.remove();
    });
    
    // Close on backdrop click
    modal.addEventListener('click', function(e) {
        if (e.target === modal) {
            modal.remove();
        }
    });
    
    // Close on Escape
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            modal.remove();
        }
    });
}

/**
 * Initialize action buttons
 */
function initializeActionButtons() {
    const actionForm = document.querySelector('form[name="changelist"]');
    if (!actionForm) return;

    const actionButton = actionForm.querySelector('button[name="index"]');
    if (actionButton) {
        actionButton.addEventListener('click', function(e) {
            const actionSelect = actionForm.querySelector('[name="action"]');
            if (!actionSelect || !actionSelect.value) {
                e.preventDefault();
                showError('Please select an action');
                return;
            }

            const checkedBoxes = actionForm.querySelectorAll('input[type="checkbox"][name="_selected_action"]:checked');
            if (checkedBoxes.length === 0) {
                e.preventDefault();
                showError('Please select at least one page');
                return;
            }

            // Show confirmation
            const action = actionSelect.options[actionSelect.selectedIndex].text;
            if (!confirm(`Are you sure you want to ${action.toLowerCase()} ${checkedBoxes.length} page(s)?`)) {
                e.preventDefault();
            }
        });
    }

    // Select all checkbox
    const selectAllCheckbox = actionForm.querySelector('#action-toggle');
    if (selectAllCheckbox) {
        selectAllCheckbox.addEventListener('change', function() {
            const checkboxes = actionForm.querySelectorAll('input[type="checkbox"][name="_selected_action"]');
            checkboxes.forEach(cb => {
                cb.checked = this.checked;
            });
        });
    }
}

/**
 * Initialize tooltips
 */
function initializeTooltips() {
    const tooltips = document.querySelectorAll('[title]');
    
    tooltips.forEach(element => {
        element.addEventListener('mouseenter', function() {
            const tooltip = document.createElement('div');
            tooltip.className = 'tooltip';
            tooltip.textContent = this.getAttribute('title');
            tooltip.style.cssText = `
                position: fixed;
                background: rgba(0, 0, 0, 0.9);
                color: white;
                padding: 8px 12px;
                border-radius: 4px;
                font-size: 12px;
                z-index: 10000;
                opacity: 0;
                transition: opacity 0.3s ease;
                white-space: nowrap;
                pointer-events: none;
            `;
            
            document.body.appendChild(tooltip);
            
            const rect = this.getBoundingClientRect();
            tooltip.style.left = (rect.left + rect.width / 2 - tooltip.offsetWidth / 2) + 'px';
            tooltip.style.top = (rect.top - tooltip.offsetHeight - 10) + 'px';
            
            setTimeout(() => tooltip.style.opacity = '1', 0);
        });
        
        element.addEventListener('mouseleave', function() {
            const tooltip = document.querySelector('.tooltip');
            if (tooltip) {
                tooltip.style.opacity = '0';
                setTimeout(() => tooltip.remove(), 300);
            }
        });
    });
}

/**
 * Keyboard shortcuts
 */
function initializeKeyboardShortcuts() {
    document.addEventListener('keydown', function(e) {
        // Ctrl/Cmd + S to save
        if ((e.ctrlKey || e.metaKey) && e.key === 's') {
            e.preventDefault();
            const submitButton = document.querySelector('.submit-row input[type="submit"]');
            if (submitButton) {
                submitButton.click();
            }
        }

        // Escape to close modals
        if (e.key === 'Escape') {
            const modals = document.querySelectorAll('[id$="-modal"]');
            modals.forEach(m => m.remove());
        }
    });
}

/**
 * Search highlighting
 */
function initializeSearchHighlight() {
    const searchInput = document.getElementById('searchbar');
    if (!searchInput) return;

    searchInput.addEventListener('input', debounce(function() {
        const searchTerm = this.value.toLowerCase();
        if (!searchTerm) return;

        const tableRows = document.querySelectorAll('#result_list tbody tr');
        
        tableRows.forEach(row => {
            const text = row.textContent.toLowerCase();
            if (text.includes(searchTerm)) {
                row.style.backgroundColor = 'rgba(76, 175, 80, 0.1)';
                row.style.borderLeft = '4px solid #4CAF50';
            } else {
                row.style.backgroundColor = '';
                row.style.borderLeft = '';
            }
        });
    }, 300));
}

/**
 * Notification system
 */
function showSuccess(message) {
    showNotification(message, 'success');
}

function showError(message) {
    showNotification(message, 'error');
}

function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            ${getIcon(type)} ${message}
        </div>
        <button class="notification-close" onclick="this.parentElement.remove()">✕</button>
    `;
    notification.style.cssText = `
        position: fixed;
        bottom: 20px;
        right: 20px;
        padding: 16px;
        border-radius: 8px;
        color: white;
        font-weight: 500;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        z-index: 10001;
        box-shadow: 0 8px 16px rgba(0, 0, 0, 0.2);
        animation: slideIn 0.3s ease-out;
    `;

    if (type === 'success') {
        notification.style.background = 'linear-gradient(135deg, #4CAF50 0%, #45a049 100%)';
    } else if (type === 'error') {
        notification.style.background = 'linear-gradient(135deg, #F44336 0%, #da190b 100%)';
    }

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => notification.remove(), 300);
    }, 4000);
}

function getIcon(type) {
    const icons = {
        success: '✓',
        error: '✕',
        warning: '⚠',
        info: 'ℹ'
    };
    return icons[type] || icons.info;
}

/**
 * Utility: Debounce function
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func.apply(this, args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * Add custom CSS for notifications and utilities
 */
const styleSheet = document.createElement('style');
styleSheet.textContent = `
    .validation-error {
        color: #F44336;
        font-size: 12px;
        margin-top: 4px;
        display: flex;
        align-items: center;
        gap: 4px;
    }

    .character-counter {
        font-size: 12px;
        color: #757575;
        margin-top: 4px;
    }

    @keyframes slideIn {
        from {
            opacity: 0;
            transform: translateY(20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    @keyframes slideOut {
        from {
            opacity: 1;
            transform: translateY(0);
        }
        to {
            opacity: 0;
            transform: translateY(20px);
        }
    }

    .notification {
        position: fixed;
        bottom: 20px;
        right: 20px;
        padding: 16px;
        border-radius: 8px;
        color: white;
        font-weight: 500;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        z-index: 10001;
        box-shadow: 0 8px 16px rgba(0, 0, 0, 0.2);
    }

    .notification-close {
        background: none;
        border: none;
        color: white;
        font-size: 18px;
        cursor: pointer;
        padding: 0;
        width: 24px;
        height: 24px;
        display: flex;
        align-items: center;
        justify-content: center;
    }

    .notification-close:hover {
        opacity: 0.8;
    }
`;
document.head.appendChild(styleSheet);
