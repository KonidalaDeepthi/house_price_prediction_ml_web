/**
 * House Price Prediction - Frontend JavaScript
 * Handles form submission, API communication, and UI updates
 */

// ===== DOM Elements =====
const predictionForm = document.getElementById('predictionForm');
const totalSqftInput = document.getElementById('totalSqft');
const bhkSelect = document.getElementById('bhk');
const bathroomsSelect = document.getElementById('bathrooms');
const balconiesSelect = document.getElementById('balconies');
const locationSelect = document.getElementById('location');
const customLocationGroup = document.getElementById('customLocationGroup');
const customLocationInput = document.getElementById('customLocation');
const predictButton = document.getElementById('predictButton');
const buttonLoader = document.getElementById('buttonLoader');
const resultsContainer = document.getElementById('resultsContainer');
const errorContainer = document.getElementById('errorContainer');
const priceResult = document.getElementById('priceResult');
const pricePerSqftResult = document.getElementById('pricePerSqftResult');
const locationResult = document.getElementById('locationResult');
const mappingNoteItem = document.getElementById('mappingNoteItem');
const mappingNote = document.getElementById('mappingNote');
const propertySummary = document.getElementById('propertySummary');

// ===== Event Listeners =====

/**
 * Handle location selection change
 * Show custom location input if "Other Location" is selected
 */
locationSelect.addEventListener('change', function() {
    const customLocationGroup = document.getElementById('customLocationGroup');
    if (this.value === 'other') {
        customLocationGroup.style.display = 'flex';
        customLocationInput.focus();
    } else {
        customLocationGroup.style.display = 'none';
        customLocationInput.value = '';
    }
});

/**
 * Handle form submission
 */
predictionForm.addEventListener('submit', async function(e) {
    e.preventDefault();
    
    // Clear previous errors
    clearError();
    
    // Validate inputs
    const validationError = validateInputs();
    if (validationError) {
        showError(validationError);
        return;
    }
    
    // Get form data
    const formData = getFormData();
    
    // Show loading state
    showLoading(true);
    
    try {
        // Send prediction request
        const response = await fetch('/api/predict/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        });
        
        const data = await response.json();
        
        if (!response.ok || !data.success) {
            throw new Error(data.error || 'Prediction failed');
        }
        
        // Display results
        displayResults(data, formData);
        
    } catch (error) {
        console.error('Error:', error);
        showError(error.message || 'An error occurred. Please try again.');
    } finally {
        showLoading(false);
    }
});

// ===== Validation Function =====

/**
 * Validate all form inputs
 * @returns {string|null} Error message if validation fails, null if successful
 */
function validateInputs() {
    const totalSqft = parseFloat(totalSqftInput.value);
    const bhk = bhkSelect.value;
    const bathrooms = bathroomsSelect.value;
    const balconies = balconiesSelect.value;
    const location = locationSelect.value;
    
    // Validate total sqft
    if (!totalSqft || totalSqft <= 0) {
        return '❌ Please enter a valid total area (greater than 0)';
    }
    if (totalSqft < 100) {
        return '❌ Total area must be at least 100 sqft';
    }
    if (totalSqft > 10000) {
        return '❌ Total area cannot exceed 10,000 sqft';
    }
    
    // Validate BHK
    if (!bhk) {
        return '❌ Please select number of bedrooms (BHK)';
    }
    
    // Validate bathrooms
    if (!bathrooms) {
        return '❌ Please select number of bathrooms';
    }
    
    // Validate balconies
    if (balconies === '') {
        return '❌ Please select number of balconies';
    }
    
    // Validate location
    if (!location) {
        return '❌ Please select a location';
    }
    
    // Validate custom location if "other" is selected
    if (location === 'other' && !customLocationInput.value.trim()) {
        return '❌ Please enter a location name when selecting "Other Location"';
    }
    
    return null; // All validations passed
}

// ===== Get Form Data =====

/**
 * Extract and prepare form data for API request
 * @returns {Object} Form data object
 */
function getFormData() {
    const location = locationSelect.value === 'other' 
        ? customLocationInput.value.trim() 
        : locationSelect.value;
    
    return {
        total_sqft: parseFloat(totalSqftInput.value),
        bhk: parseInt(bhkSelect.value),
        bath: parseInt(bathroomsSelect.value),
        balcony: parseInt(balconiesSelect.value),
        location: location
    };
}

// ===== Display Results =====

/**
 * Display prediction results on the page
 * @param {Object} data - Response data from API
 * @param {Object} formData - Original form data submitted
 */
function displayResults(data, formData) {
    // Hide form, show results
    predictionForm.style.display = 'none';
    resultsContainer.style.display = 'block';
    
    // Format and display price
    const priceInLakhs = data.predicted_price_lakhs;
    const crores = data.predicted_price_crores;
    priceResult.textContent = `₹${priceInLakhs.toLocaleString('en-IN', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    })} Lakhs`;
    
    // Format and display price per sqft
    const pricePerSqft = data.price_per_sqft;
    pricePerSqftResult.textContent = `₹${pricePerSqft.toLocaleString('en-IN')} / sqft`;
    
    // Display location used
    locationResult.textContent = data.location_used;
    
    // Show mapping note if location was mapped
    if (data.location_mapped) {
        mappingNoteItem.style.display = 'flex';
        const originalLocation = formData.location;
        mappingNote.textContent = `Location "${originalLocation}" was mapped to "${data.location_used}" (unknown location)`;
    } else {
        mappingNoteItem.style.display = 'none';
    }
    
    // Update property summary
    propertySummary.innerHTML = `
        <li><strong>Total Area:</strong> ${formData.total_sqft.toLocaleString('en-IN')} sqft</li>
        <li><strong>Bedrooms (BHK):</strong> ${formData.bhk}</li>
        <li><strong>Bathrooms:</strong> ${formData.bath}</li>
        <li><strong>Balconies:</strong> ${formData.balcony}</li>
        <li><strong>Location:</strong> ${formData.location}</li>
        <li><strong>Price per sqft:</strong> ₹${pricePerSqft.toLocaleString('en-IN')}</li>
    `;
    
    // Scroll to results
    setTimeout(() => {
        resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);
}

// ===== Error Handling =====

/**
 * Display error message
 * @param {string} message - Error message to display
 */
function showError(message) {
    errorContainer.style.display = 'block';
    document.getElementById('errorMessage').textContent = message;
    errorContainer.scrollIntoView({ behavior: 'smooth' });
}

/**
 * Clear error message
 */
function clearError() {
    errorContainer.style.display = 'none';
    document.getElementById('errorMessage').textContent = '';
}

// ===== Loading State =====

/**
 * Toggle loading state of submit button
 * @param {boolean} isLoading - Whether loading is in progress
 */
function showLoading(isLoading) {
    predictButton.disabled = isLoading;
    
    if (isLoading) {
        document.querySelector('.button-text').style.display = 'none';
        buttonLoader.style.display = 'inline-block';
    } else {
        document.querySelector('.button-text').style.display = 'inline';
        buttonLoader.style.display = 'none';
    }
}

// ===== Reset Form =====

/**
 * Reset form and show prediction form again
 */
function resetForm() {
    predictionForm.reset();
    resultsContainer.style.display = 'none';
    predictionForm.style.display = 'grid';
    customLocationGroup.style.display = 'none';
    clearError();
    totalSqftInput.focus();
}

/**
 * Clear error and focus on form
 */
function clearError() {
    errorContainer.style.display = 'none';
    predictionForm.focus();
}

// ===== Form Input Enhancements =====

/**
 * Format total sqft input as user types
 */
totalSqftInput.addEventListener('input', function() {
    if (this.value && this.value < 0) {
        this.value = '';
    }
});

/**
 * Handle Enter key press in last input
 */
customLocationInput.addEventListener('keypress', function(e) {
    if (e.key === 'Enter') {
        predictionForm.dispatchEvent(new Event('submit'));
    }
});

// ===== Page Load =====

/**
 * Initialize page on load
 */
document.addEventListener('DOMContentLoaded', function() {
    console.log('✓ House Price Prediction App Loaded Successfully');
    console.log('✓ API Endpoint: /api/predict/');
    console.log('✓ Ready to accept predictions');
    
    // Set focus on first input
    totalSqftInput.focus();
});

// ===== API Error Logging =====

/**
 * Log API responses for debugging
 */
const originalFetch = window.fetch;
window.fetch = function(...args) {
    return originalFetch.apply(this, args).then(response => {
        if (!response.ok) {
            console.warn(`API Response Error: ${response.status} ${response.statusText}`);
        }
        return response;
    });
};
