/**
 * Topic Admin Enhancement JavaScript
 * Provides image preview, form validation, and interactive UI enhancements
 */

(function(document) {
    'use strict';
    
    // ==================== Initialization ====================
    
    document.addEventListener('DOMContentLoaded', function() {
        initializeFormEnhancements();
        initializeImagePreview();
        initializeFieldsetEnhancements();
        initializeFormValidation();
    });
    
    // ==================== Form Enhancements ====================
    
    function initializeFormEnhancements() {
        // Add focus animations to all input fields
        const inputs = document.querySelectorAll('input[type="text"], input[type="file"], textarea, select');
        
        inputs.forEach(input => {
            // Add focus event
            input.addEventListener('focus', function() {
                this.parentElement.classList.add('focused');
                this.style.transform = 'scale(1.01)';
            });
            
            // Add blur event
            input.addEventListener('blur', function() {
                this.parentElement.classList.remove('focused');
                this.style.transform = 'scale(1)';
            });
            
            // Add input event for real-time validation
            input.addEventListener('input', function() {
                validateField(this);
            });
        });
    }
    
    // ==================== Image Preview ====================
    
    function initializeImagePreview() {
        const imageInput = document.querySelector('input[type="file"][name="image"]');
        
        if (imageInput) {
            imageInput.addEventListener('change', function(e) {
                const file = e.target.files[0];
                
                if (file) {
                    // Show file size validation
                    const maxSizeMB = 5;
                    const fileSizeMB = file.size / (1024 * 1024);
                    
                    if (fileSizeMB > maxSizeMB) {
                        showFileSizeError(fileSizeMB, maxSizeMB);
                        this.value = '';
                        return;
                    }
                    
                    // Show image preview
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        displayImagePreview(e.target.result);
                    };
                    reader.readAsDataURL(file);
                }
            });
        }
    }
    
    function displayImagePreview(imageData) {
        // Try to find or create preview container
        const previewContainer = document.querySelector('.image-preview-container') || 
                               document.querySelector('input[name="image"]').parentElement;
        
        // Remove existing preview if any
        const existingPreview = previewContainer.querySelector('.file-preview');
        if (existingPreview) {
            existingPreview.remove();
        }
        
        // Create preview element
        const preview = document.createElement('div');
        preview.className = 'file-preview';
        preview.style.cssText = `
            margin-top: 12px;
            padding: 12px;
            background-color: #F5F5F5;
            border-radius: 8px;
            border: 2px solid #E0E0E0;
        `;
        
        const img = document.createElement('img');
        img.src = imageData;
        img.style.cssText = `
            max-width: 300px;
            max-height: 300px;
            border-radius: 6px;
            box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
            display: block;
            margin: 0 auto;
        `;
        
        const caption = document.createElement('div');
        caption.style.cssText = `
            text-align: center;
            margin-top: 8px;
            color: #757575;
            font-size: 12px;
            font-weight: 600;
        `;
        caption.textContent = 'Preview: Image will be used for the topic';
        
        preview.appendChild(img);
        preview.appendChild(caption);
        previewContainer.appendChild(preview);
    }
    
    function showFileSizeError(actualSize, maxSize) {
        const alert = document.createElement('div');
        alert.style.cssText = `
            background-color: rgba(244, 67, 54, 0.1);
            border-left: 4px solid #F44336;
            color: #F44336;
            padding: 12px 16px;
            margin: 10px 0;
            border-radius: 4px;
            font-weight: 600;
            animation: slideIn 0.3s ease-out;
        `;
        alert.innerHTML = `<span>✗</span> File size (${actualSize.toFixed(2)}MB) exceeds maximum (${maxSize}MB)`;
        
        const fileInput = document.querySelector('input[type="file"][name="image"]');
        if (fileInput) {
            fileInput.parentElement.insertBefore(alert, fileInput);
            setTimeout(() => alert.remove(), 5000);
        }
    }
    
    // ==================== Fieldset Enhancements ====================
    
    function initializeFieldsetEnhancements() {
        const fieldsets = document.querySelectorAll('fieldset');
        
        fieldsets.forEach((fieldset, index) => {
            const h2 = fieldset.querySelector('h2');
            
            if (h2) {
                h2.style.cursor = 'pointer';
                h2.style.userSelect = 'none';
                h2.addEventListener('click', function() {
                    toggleFieldset(fieldset);
                });
                
                // Add collapse indicator
                const indicator = document.createElement('span');
                indicator.className = 'collapse-indicator';
                indicator.style.cssText = `
                    float: right;
                    transition: transform 0.3s ease;
                    font-size: 16px;
                `;
                indicator.textContent = '▼';
                h2.appendChild(indicator);
                
                // Highlight special fieldsets
                if (h2.textContent.includes('🖼️')) {
                    h2.style.backgroundColor = '#FF6B6B';
                    h2.style.backgroundImage = 'linear-gradient(135deg, #FF4081 0%, #EC407A 100%)';
                }
            }
        });
    }
    
    function toggleFieldset(fieldset) {
        const h2 = fieldset.querySelector('h2');
        if (!h2) return;
        
        const isCollapsed = fieldset.classList.contains('collapsed');
        const indicator = h2.querySelector('.collapse-indicator');
        
        if (isCollapsed) {
            fieldset.classList.remove('collapsed');
            if (indicator) indicator.style.transform = 'rotate(0deg)';
        } else {
            fieldset.classList.add('collapsed');
            if (indicator) indicator.style.transform = 'rotate(-90deg)';
        }
    }
    
    // ==================== Form Validation ====================
    
    function initializeFormValidation() {
        const form = document.querySelector('.admin-change-form') || document.querySelector('form');
        
        if (form) {
            form.addEventListener('submit', function(e) {
                if (!validateForm(form)) {
                    e.preventDefault();
                    showValidationError('Please fix the errors below before submitting.');
                }
            });
        }
    }
    
    function validateField(field) {
        const name = field.getAttribute('name');
        const value = field.value.trim();
        
        // Topic title validation
        if (name === 'title') {
            if (value.length < 2) {
                showFieldError(field, 'Topic title must be at least 2 characters');
                return false;
            }
            if (value.length > 255) {
                showFieldError(field, 'Topic title must be less than 255 characters');
                return false;
            }
            clearFieldError(field);
        }
        
        return true;
    }
    
    function validateForm(form) {
        let isValid = true;
        const inputs = form.querySelectorAll('input, textarea, select');
        
        inputs.forEach(input => {
            if (!validateField(input)) {
                isValid = false;
            }
        });
        
        return isValid;
    }
    
    function showFieldError(field, message) {
        clearFieldError(field);
        
        const errorElement = document.createElement('div');
        errorElement.className = 'field-error';
        errorElement.style.cssText = `
            color: #F44336;
            font-size: 12px;
            margin-top: 4px;
            font-weight: 600;
            animation: slideIn 0.3s ease-out;
        `;
        errorElement.textContent = '✗ ' + message;
        
        field.parentElement.appendChild(errorElement);
        field.style.borderColor = '#F44336';
        field.style.backgroundColor = 'rgba(244, 67, 54, 0.05)';
    }
    
    function clearFieldError(field) {
        const errorElement = field.parentElement.querySelector('.field-error');
        if (errorElement) {
            errorElement.remove();
        }
        field.style.borderColor = '';
        field.style.backgroundColor = '';
    }
    
    function showValidationError(message) {
        const existingAlert = document.querySelector('.validation-alert');
        if (existingAlert) {
            existingAlert.remove();
        }
        
        const alert = document.createElement('div');
        alert.className = 'validation-alert';
        alert.style.cssText = `
            background-color: rgba(244, 67, 54, 0.1);
            border-left: 4px solid #F44336;
            color: #F44336;
            padding: 12px 16px;
            margin-bottom: 20px;
            border-radius: 4px;
            font-weight: 600;
            display: flex;
            align-items: center;
            gap: 8px;
            animation: slideIn 0.3s ease-out;
        `;
        alert.innerHTML = '<span>✗</span><span>' + message + '</span>';
        
        const form = document.querySelector('.admin-change-form') || document.querySelector('form');
        if (form) {
            form.insertBefore(alert, form.firstChild);
            alert.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }
    
    // ==================== Add Animations to CSS ====================
    
    const style = document.createElement('style');
    style.textContent = `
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
        
        @keyframes fadeOut {
            from {
                opacity: 1;
            }
            to {
                opacity: 0;
            }
        }
        
        .focused {
            filter: drop-shadow(0 4px 8px rgba(25, 118, 210, 0.2));
        }
        
        .collapsed fieldset > div {
            display: none !important;
        }
        
        .collapsed .help {
            display: none !important;
        }
    `;
    document.head.appendChild(style);
    
})(document);
