/**
 * Bridge Select2 between jQuery instances and wait for availability
 * @param {Function} callback - Function to call when Select2 is available
 * @param {number} maxAttempts - Maximum number of attempts to find Select2
 * @param {number} attempts - Current attempt number
 */
function bridgeSelect2AndWait(callback, maxAttempts = 50, attempts = 0) {
    const jq = window.jQuery || $;
    const djangoJq = window.django ? window.django.jQuery : null;
    
    // Check if Select2 is available on any jQuery instance
    let select2Available = false;
    let activeJQuery = null;
    
    if (jq && jq.fn && jq.fn.select2) {
        select2Available = true;
        activeJQuery = jq;
    } else if (djangoJq && djangoJq.fn && djangoJq.fn.select2) {
        select2Available = true;
        activeJQuery = djangoJq;
    }
    
    if (select2Available) {
        // Bridge Select2 to both jQuery instances if needed
        if (jq && !jq.fn.select2 && activeJQuery.fn.select2) {
            jq.fn.select2 = activeJQuery.fn.select2;
        }
        if (djangoJq && !djangoJq.fn.select2 && activeJQuery.fn.select2) {
            djangoJq.fn.select2 = activeJQuery.fn.select2;
        }
        
        callback(activeJQuery);
    } else if (attempts < maxAttempts) {
        setTimeout(() => {
            bridgeSelect2AndWait(callback, maxAttempts, attempts + 1);
        }, 100);
    }
}

// Initialize when document is ready and Select2 is available
$(document).ready(() => {
    bridgeSelect2AndWait(initializeCustomSelect2);
});

/**
 * Initialize custom Select2 configurations
 * @param {Object} activeJQuery - The jQuery instance with Select2 available
 */
function initializeCustomSelect2(activeJQuery) {
    // Use the provided jQuery instance, or fallback to global ones
    const jq = activeJQuery || window.django && window.django.jQuery || window.jQuery || $;
    
    if (!jq || !jq.fn || !jq.fn.select2) {
        return;
    }
    
    // Minimal and safe Select2 initialization - only apply to explicitly marked elements
    // NO DOM option filtering that could hide Test names or other content
    
    // Only initialize Select2 on elements that explicitly have select2 class or data attribute
    jq('select.select2, select[data-select2="true"]').each(function() {
        const $this = jq(this);
        
        // Skip if already initialized
        if ($this.hasClass('select2-hidden-accessible')) {
            return;
        }
        
        try {
            $this.select2({
                placeholder: "Select an option...",
                allowClear: true,
                width: '100%',
                language: {
                    noResults: () => "No results found",
                    searching: () => "Searching..."
                }
            });
        } catch (e) {
            console.error('Error initializing Select2:', e);
        }
    });
}

