/* Polls Admin Enhancement JavaScript - Material Design 3 */

'use strict';

document.addEventListener('DOMContentLoaded', function() {
    // Initialize all features
    initializeFormValidation();
    initializeTooltips();
    initializeStatusBadges();
    initializeEditButtons();
    initializeActionButtons();
    initializeDragAndDrop();
    initializeFieldCollapse();
    initializeSearchHighlight();
});

/**
 * Form Validation System
 * Validates poll forms in real-time with visual feedback
 */
function initializeFormValidation() {
    const form = document.querySelector('.admin-form form');
    if (!form) return;

    const titleField = form.querySelector('[name="title"]');
    const descriptionField = form.querySelector('[name="description"]');

    // Title validation
    if (titleField) {
        titleField.addEventListener('blur', function() {
            validatePollTitle(this);
        });
        
        titleField.addEventListener('input', debounce(function() {
            validatePollTitle(this, true);
        }, 300));
    }

    // Description validation
    if (descriptionField) {
        descriptionField.addEventListener('blur', function() {
            validateDescription(this);
        });
    }

    // Form submission
    form.addEventListener('submit', function(e) {
        if (!validateForm(this)) {
            e.preventDefault();
            showError('Please fix the validation errors');
        }
    });
}

/**
 * Validate poll title
 */
function validatePollTitle(element, liveValidation = false) {
    const value = element.value.trim();
    const container = element.closest('.form-row') || element.parentElement;
    let errorMsg = container.querySelector('.validation-error');

    if (!value) {
        if (!errorMsg) {
            errorMsg = document.createElement('div');
            errorMsg.className = 'validation-error';
            container.appendChild(errorMsg);
        }
        errorMsg.textContent = '⚠️ Poll title is required';
        element.style.borderColor = '#F44336';
        return false;
    }

    if (value.length < 5) {
        if (!errorMsg) {
            errorMsg = document.createElement('div');
            errorMsg.className = 'validation-error';
            container.appendChild(errorMsg);
        }
        errorMsg.textContent = '⚠️ Title must be at least 5 characters';
        element.style.borderColor = '#F44336';
        return false;
    }

    if (value.length > 500) {
        if (!errorMsg) {
            errorMsg = document.createElement('div');
            errorMsg.className = 'validation-error';
            container.appendChild(errorMsg);
        }
        errorMsg.textContent = '⚠️ Title must not exceed 500 characters';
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
 * Validate description field
 */
function validateDescription(element) {
    const value = element.value.trim();
    const container = element.closest('.form-row') || element.parentElement;
    let errorMsg = container.querySelector('.validation-error');

    if (value && value.length > 5000) {
        if (!errorMsg) {
            errorMsg = document.createElement('div');
            errorMsg.className = 'validation-error';
            container.appendChild(errorMsg);
        }
        errorMsg.textContent = '⚠️ Description must not exceed 5000 characters';
        element.style.borderColor = '#F44336';
        return false;
    }

    element.style.borderColor = '';
    if (errorMsg) errorMsg.remove();
    return true;
}

/**
 * Validate entire form
 */
function validateForm(form) {
    const titleField = form.querySelector('[name="title"]');
    let isValid = true;

    if (titleField && !validatePollTitle(titleField)) {
        isValid = false;
    }

    return isValid;
}

/**
 * Initialize interactive tooltips
 */
function initializeTooltips() {
    const tooltips = document.querySelectorAll('[title]');
    
    tooltips.forEach(element => {
        element.addEventListener('mouseenter', function() {
            const tooltip = document.createElement('div');
            tooltip.className = 'tooltip';
            tooltip.textContent = this.getAttribute('title');
            
            document.body.appendChild(tooltip);
            
            const rect = this.getBoundingClientRect();
            tooltip.style.left = (rect.left + rect.width / 2 - tooltip.offsetWidth / 2) + 'px';
            tooltip.style.top = (rect.top - tooltip.offsetHeight - 10) + 'px';
            
            setTimeout(() => tooltip.classList.add('show'), 0);
        });
        
        element.addEventListener('mouseleave', function() {
            const tooltip = document.querySelector('.tooltip.show');
            if (tooltip) {
                tooltip.classList.remove('show');
                setTimeout(() => tooltip.remove(), 300);
            }
        });
    });
}

/**
 * Initialize status badge interactions
 */
function initializeStatusBadges() {
    const badges = document.querySelectorAll('.status-badge, .interaction-badge');
    
    badges.forEach(badge => {
        badge.addEventListener('click', function(e) {
            e.stopPropagation();
            
            // Add pulse animation
            this.style.animation = 'none';
            setTimeout(() => {
                this.style.animation = 'pulse 0.6s ease-out';
            }, 0);
        });
        
        // Add hover effect
        badge.addEventListener('mouseenter', function() {
            this.style.transform = 'scale(1.05)';
        });
        
        badge.addEventListener('mouseleave', function() {
            this.style.transform = 'scale(1)';
        });
    });
}

/**
 * Initialize edit buttons with ripple effect
 */
function initializeEditButtons() {
    const editButtons = document.querySelectorAll('.poll-edit-btn');
    
    editButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            addRippleEffect(e, this);
        });
        
        // Keyboard accessibility
        button.addEventListener('keypress', function(e) {
            if (e.key === 'Enter' || e.key === ' ') {
                this.click();
            }
        });
    });
}

/**
 * Add ripple effect to buttons
 */
function addRippleEffect(e, element) {
    const ripple = document.createElement('span');
    ripple.className = 'ripple';
    
    const rect = element.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const x = e.clientX - rect.left - size / 2;
    const y = e.clientY - rect.top - size / 2;
    
    ripple.style.width = ripple.style.height = size + 'px';
    ripple.style.left = x + 'px';
    ripple.style.top = y + 'px';
    
    element.appendChild(ripple);
    
    setTimeout(() => ripple.remove(), 600);
}

/**
 * Initialize action buttons (bulk actions)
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
                showError('Please select at least one poll');
                return;
            }

            // Show confirmation dialog
            const action = actionSelect.options[actionSelect.selectedIndex].text;
            if (!confirm(`Are you sure you want to ${action.toLowerCase()} ${checkedBoxes.length} poll(s)?`)) {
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
            updateSelectedCount();
        });
    }

    // Individual checkboxes
    const individualCheckboxes = actionForm.querySelectorAll('input[type="checkbox"][name="_selected_action"]');
    individualCheckboxes.forEach(checkbox => {
        checkbox.addEventListener('change', updateSelectedCount);
    });
}

/**
 * Update selected polls count
 */
function updateSelectedCount() {
    const actionForm = document.querySelector('form[name="changelist"]');
    if (!actionForm) return;

    const checkedBoxes = actionForm.querySelectorAll('input[type="checkbox"][name="_selected_action"]:checked');
    const countDisplay = document.querySelector('.action-counter');

    if (countDisplay) {
        if (checkedBoxes.length > 0) {
            countDisplay.textContent = `${checkedBoxes.length} poll(s) selected`;
            countDisplay.style.display = 'block';
        } else {
            countDisplay.style.display = 'none';
        }
    }
}

/**
 * Drag and drop file upload support
 */
function initializeDragAndDrop() {
    const dropZones = document.querySelectorAll('.file-upload-area');
    
    dropZones.forEach(zone => {
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            zone.addEventListener(eventName, preventDefaults, false);
        });

        ['dragenter', 'dragover'].forEach(eventName => {
            zone.addEventListener(eventName, highlight, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            zone.addEventListener(eventName, unhighlight, false);
        });

        zone.addEventListener('drop', handleDrop, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    function highlight(e) {
        this.classList.add('highlight');
    }

    function unhighlight(e) {
        this.classList.remove('highlight');
    }

    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        processFiles(files);
    }

    function processFiles(files) {
        const fileInput = document.querySelector('input[type="file"]');
        if (fileInput && files.length > 0) {
            fileInput.files = files;
            showSuccess(`${files.length} file(s) selected`);
        }
    }
}

/**
 * Field collapse/expand functionality
 */
function initializeFieldCollapse() {
    const collapseHeadings = document.querySelectorAll('.collapse h2');
    
    collapseHeadings.forEach(heading => {
        heading.style.cursor = 'pointer';
        
        heading.addEventListener('click', function() {
            const fieldset = this.closest('.collapse');
            if (!fieldset) return;

            const content = fieldset.querySelector('.form-row, ul');
            if (!content) return;

            const isOpen = fieldset.dataset.open !== 'true';
            fieldset.dataset.open = isOpen;

            this.style.transform = isOpen ? 'rotate(0)' : 'rotate(-90deg)';
            
            // Animate collapse/expand
            if (isOpen) {
                content.style.display = 'block';
                content.style.animation = 'slideIn 0.3s ease-out';
            } else {
                content.style.animation = 'none';
                setTimeout(() => {
                    content.style.display = 'none';
                }, 0);
            }
        });
    });
}

/**
 * Highlight search results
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
 * Utility: Notification system
 */
function showSuccess(message) {
    showNotification(message, 'success');
}

function showError(message) {
    showNotification(message, 'error');
}

function showWarning(message) {
    showNotification(message, 'warning');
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

    document.body.appendChild(notification);
    notification.style.animation = 'slideIn 0.3s ease-out';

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
 * Utility: Debounce function for performance
 */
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

/**
 * Utility: Keyboard shortcuts
 */
document.addEventListener('keydown', function(e) {
    // Ctrl/Cmd + S to save (if form exists)
    if ((e.ctrlKey || e.metaKey) && e.key === 's') {
        e.preventDefault();
        const submitButton = document.querySelector('.submit-row input[type="submit"]');
        if (submitButton) {
            submitButton.click();
        }
    }

    // Escape to close notifications
    if (e.key === 'Escape') {
        const notifications = document.querySelectorAll('.notification');
        notifications.forEach(n => n.remove());
    }
});

/**
 * Character counter for fields
 */
function initializeCharacterCounters() {
    const fieldsWithCounters = [
        { selector: '[name="title"]', limit: 500 },
        { selector: '[name="description"]', limit: 5000 }
    ];

    fieldsWithCounters.forEach(field => {
        const element = document.querySelector(field.selector);
        if (!element) return;

        const counter = document.createElement('div');
        counter.className = 'character-counter';
        counter.style.fontSize = '12px';
        counter.style.color = '#757575';
        counter.style.marginTop = '4px';
        element.parentElement.appendChild(counter);

        update();
        element.addEventListener('input', update);

        function update() {
            const current = element.value.length;
            const remaining = field.limit - current;
            counter.textContent = `${current} / ${field.limit} characters`;
            
            if (remaining < 50) {
                counter.style.color = '#FF9800';
            } else if (remaining < 0) {
                counter.style.color = '#F44336';
            } else {
                counter.style.color = '#757575';
            }
        }
    });
}

// Initialize character counters when form loads
if (document.querySelector('.admin-form form')) {
    initializeCharacterCounters();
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

    .tooltip {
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
    }

    .tooltip.show {
        opacity: 1;
    }

    .ripple {
        position: absolute;
        border-radius: 50%;
        background: rgba(255, 255, 255, 0.6);
        transform: scale(0);
        animation: ripple-animation 0.6s ease-out;
        pointer-events: none;
    }

    @keyframes ripple-animation {
        to {
            transform: scale(4);
            opacity: 0;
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
        max-width: 400px;
    }

    .notification-success {
        background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
    }

    .notification-error {
        background: linear-gradient(135deg, #F44336 0%, #da190b 100%);
    }

    .notification-warning {
        background: linear-gradient(135deg, #FF9800 0%, #e68900 100%);
    }

    .notification-info {
        background: linear-gradient(135deg, #2196F3 0%, #0b7dda 100%);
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

    .action-counter {
        display: none;
        padding: 8px 12px;
        background: #E3F2FD;
        color: #1976D2;
        border-radius: 4px;
        font-weight: 600;
        font-size: 13px;
        margin-bottom: 12px;
    }

    .file-upload-area {
        border: 2px dashed #1976D2;
        border-radius: 8px;
        padding: 20px;
        text-align: center;
        cursor: pointer;
        transition: all 0.3s ease;
        background: rgba(25, 118, 210, 0.02);
    }

    .file-upload-area:hover {
        border-color: #42A5F5;
        background: rgba(25, 118, 210, 0.05);
    }

    .file-upload-area.highlight {
        border-color: #1565C0;
        background: rgba(25, 118, 210, 0.1);
        transform: scale(1.02);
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

    @keyframes pulse {
        0% {
            box-shadow: 0 0 0 0 rgba(25, 118, 210, 0.7);
        }
        70% {
            box-shadow: 0 0 0 10px rgba(25, 118, 210, 0);
        }
        100% {
            box-shadow: 0 0 0 0 rgba(25, 118, 210, 0);
        }
    }
`;
document.head.appendChild(styleSheet);
