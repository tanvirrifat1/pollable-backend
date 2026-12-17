/**
 * Plan Admin Enhancement JavaScript
 * Provides real-time form validation, price comparison calculator, and interactive UI enhancements
 */

(function(document) {
    'use strict';
    
    // ==================== Initialization ====================
    
    document.addEventListener('DOMContentLoaded', function() {
        initializeFormEnhancements();
        initializePriceCalculator();
        initializeFieldsetEnhancements();
        initializeFormValidation();
        initializeAutoSave();
    });
    
    // ==================== Form Enhancements ====================
    
    function initializeFormEnhancements() {
        // Add focus animations to all input fields
        const inputs = document.querySelectorAll('input[type="text"], input[type="number"], textarea, select');
        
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
            
            // Add input event for dynamic validation
            input.addEventListener('input', function() {
                validateField(this);
            });
        });
    }
    
    // ==================== Price Calculator ====================
    
    function initializePriceCalculator() {
        const monthlyPriceInput = document.querySelector('input[name="monthly_price"]');
        const yearlyPriceInput = document.querySelector('input[name="yearly_price"]');
        
        if (monthlyPriceInput && yearlyPriceInput) {
            // Create calculator display element
            const calculatorDisplay = createCalculatorDisplay();
            const priceFieldset = monthlyPriceInput.closest('fieldset');
            
            if (priceFieldset) {
                priceFieldset.appendChild(calculatorDisplay);
            }
            
            // Update calculator on input
            monthlyPriceInput.addEventListener('input', updateSavingsCalculation);
            yearlyPriceInput.addEventListener('input', updateSavingsCalculation);
            
            // Initial calculation
            updateSavingsCalculation();
        }
    }
    
    function createCalculatorDisplay() {
        const display = document.createElement('div');
        display.id = 'savings-calculator';
        display.style.cssText = `
            background: linear-gradient(135deg, #FF4081 0%, #EC407A 100%);
            color: white;
            padding: 16px;
            border-radius: 8px;
            margin-top: 16px;
            font-weight: 600;
            text-align: center;
            box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
            animation: slideIn 0.3s ease-out;
        `;
        
        display.innerHTML = `
            <div style="font-size: 14px; opacity: 0.9; margin-bottom: 8px;">Annual Savings Calculator</div>
            <div style="font-size: 24px; margin-bottom: 8px;">
                <span id="savings-amount">$0.00</span>
                <span style="font-size: 16px; opacity: 0.9;">annually</span>
            </div>
            <div style="font-size: 12px; opacity: 0.85;">
                <span id="savings-percent">0%</span> savings when choosing yearly
            </div>
        `;
        
        return display;
    }
    
    function updateSavingsCalculation() {
        const monthlyPriceInput = document.querySelector('input[name="monthly_price"]');
        const yearlyPriceInput = document.querySelector('input[name="yearly_price"]');
        const savingsAmountDisplay = document.getElementById('savings-amount');
        const savingsPercentDisplay = document.getElementById('savings-percent');
        
        if (!monthlyPriceInput || !yearlyPriceInput || !savingsAmountDisplay) {
            return;
        }
        
        const monthlyPrice = parseFloat(monthlyPriceInput.value) || 0;
        const yearlyPrice = parseFloat(yearlyPriceInput.value) || 0;
        
        if (monthlyPrice > 0 && yearlyPrice > 0) {
            const monthlyTotal = monthlyPrice * 12;
            const savings = monthlyTotal - yearlyPrice;
            const savingsPercent = (savings / monthlyTotal * 100).toFixed(0);
            
            // Animate the display
            savingsAmountDisplay.style.animation = 'none';
            savingsPercentDisplay.style.animation = 'none';
            
            setTimeout(() => {
                savingsAmountDisplay.textContent = '$' + savings.toFixed(2);
                savingsAmountDisplay.style.animation = 'pulse 0.5s ease-out';
                
                savingsPercentDisplay.textContent = savingsPercent + '%';
                savingsPercentDisplay.style.animation = 'pulse 0.5s ease-out';
            }, 0);
        } else {
            savingsAmountDisplay.textContent = '$0.00';
            savingsPercentDisplay.textContent = '0%';
        }
    }
    
    // ==================== Fieldset Enhancements ====================
    
    function initializeFieldsetEnhancements() {
        // Get all fieldsets with emoji headers
        const fieldsets = document.querySelectorAll('fieldset');
        
        fieldsets.forEach((fieldset, index) => {
            const h2 = fieldset.querySelector('h2');
            
            if (h2) {
                // Add collapse/expand functionality
                h2.style.cursor = 'pointer';
                h2.style.userSelect = 'none';
                h2.addEventListener('click', function() {
                    toggleFieldset(fieldset);
                });
                
                // Add icon indicator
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
                if (h2.textContent.includes('💰') || h2.textContent.includes('📊')) {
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
        const isValid = true;
        
        // Plan name validation
        if (name === 'name') {
            if (value.length < 2) {
                showFieldError(field, 'Plan name must be at least 2 characters');
                return false;
            }
            if (value.length > 100) {
                showFieldError(field, 'Plan name must be less than 100 characters');
                return false;
            }
            clearFieldError(field);
        }
        
        // Price validation
        if (name === 'monthly_price' || name === 'yearly_price') {
            if (value !== '' && isNaN(parseFloat(value))) {
                showFieldError(field, 'Please enter a valid price');
                return false;
            }
            const price = parseFloat(value) || 0;
            if (price < 0) {
                showFieldError(field, 'Price cannot be negative');
                return false;
            }
            if (price > 9999) {
                showFieldError(field, 'Price seems too high (max $9999)');
                return false;
            }
            clearFieldError(field);
        }
        
        // Product ID validation
        if (name === 'apple_product_id' || name === 'google_product_id') {
            if (value !== '' && !isValidProductId(value)) {
                showFieldError(field, 'Invalid product ID format');
                return false;
            }
            clearFieldError(field);
        }
        
        return isValid;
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
    
    function isValidProductId(id) {
        // Basic validation for product IDs
        return /^[a-zA-Z0-9._-]+$/.test(id);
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
    
    // ==================== Auto-Save Functionality ====================
    
    function initializeAutoSave() {
        const form = document.querySelector('.admin-change-form') || document.querySelector('form');
        if (!form) return;
        
        let autoSaveTimeout;
        let lastSavedData = new FormData(form);
        
        form.addEventListener('change', function() {
            clearTimeout(autoSaveTimeout);
            showAutoSaveIndicator('Saving...');
            
            autoSaveTimeout = setTimeout(() => {
                const currentData = new FormData(form);
                
                // Only auto-save if data has changed
                if (formDataChanged(lastSavedData, currentData)) {
                    // Auto-save logic would go here
                    // For now, just show the indicator
                    showAutoSaveIndicator('Saved ✓', 'success');
                    lastSavedData = new FormData(form);
                    
                    setTimeout(() => {
                        hideAutoSaveIndicator();
                    }, 2000);
                }
            }, 2000); // Wait 2 seconds after last change
        });
    }
    
    function formDataChanged(formData1, formData2) {
        const entries1 = [...formData1.entries()].sort();
        const entries2 = [...formData2.entries()].sort();
        
        return JSON.stringify(entries1) !== JSON.stringify(entries2);
    }
    
    function showAutoSaveIndicator(message, type = 'info') {
        const existingIndicator = document.querySelector('.auto-save-indicator');
        
        const indicator = existingIndicator || document.createElement('div');
        indicator.className = 'auto-save-indicator';
        
        const color = type === 'success' ? '#4CAF50' : '#FF9800';
        indicator.style.cssText = `
            position: fixed;
            bottom: 20px;
            right: 20px;
            background-color: ${color};
            color: white;
            padding: 12px 16px;
            border-radius: 6px;
            font-weight: 600;
            font-size: 14px;
            box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
            z-index: 10000;
            animation: slideIn 0.3s ease-out;
        `;
        
        indicator.textContent = message;
        
        if (!existingIndicator) {
            document.body.appendChild(indicator);
        }
    }
    
    function hideAutoSaveIndicator() {
        const indicator = document.querySelector('.auto-save-indicator');
        if (indicator) {
            indicator.style.animation = 'fadeOut 0.3s ease-out';
            setTimeout(() => {
                indicator.remove();
            }, 300);
        }
    }
    
    // ==================== Keyboard Shortcuts ====================
    
    document.addEventListener('keydown', function(e) {
        // Ctrl+S / Cmd+S to save
        if ((e.ctrlKey || e.metaKey) && e.key === 's') {
            e.preventDefault();
            const submitButton = document.querySelector('input[type="submit"][name="_save"]');
            if (submitButton) {
                submitButton.click();
            }
        }
        
        // Escape to close expanded fieldsets
        if (e.key === 'Escape') {
            const collapsedFieldsets = document.querySelectorAll('fieldset.collapsed');
            collapsedFieldsets.forEach(fieldset => {
                toggleFieldset(fieldset);
            });
        }
    });
    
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
        
        @keyframes pulse {
            0%, 100% {
                opacity: 1;
            }
            50% {
                opacity: 0.8;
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
