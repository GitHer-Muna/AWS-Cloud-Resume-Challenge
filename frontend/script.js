// Visitor counter functionality
// Author: Learning DevOps through hands-on practice

// API Gateway URL - Set this after deploying the backend
// Get this from: aws cloudformation describe-stacks --stack-name cloud-resume-backend --query 'Stacks[0].Outputs[?OutputKey==`VisitorCounterApi`].OutputValue' --output text
const API_URL = 'YOUR_API_GATEWAY_URL_HERE'; // Replace with your API Gateway URL after deployment

// Check if API URL is configured
const isConfigured = API_URL && !API_URL.includes('YOUR_API_GATEWAY_URL_HERE');

// Function to fetch and update visitor count
async function updateVisitorCount() {
    const counterElement = document.getElementById('visitor-count');
    
    // Check if API URL is configured
    if (!isConfigured) {
        console.warn('API URL not configured yet. Please update script.js with your API Gateway URL.');
        counterElement.textContent = '---';
        counterElement.title = 'Counter not yet configured. Deploy backend infrastructure first.';
        return;
    }
    
    try {
        // Show loading state
        counterElement.textContent = 'Loading...';
        
        // Make API call to get and increment counter
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            mode: 'cors'
        });
        
        // Check if request was successful
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        // Parse the JSON response
        const data = await response.json();
        
        // Update the counter display
        if (data.count !== undefined) {
            counterElement.textContent = data.count.toLocaleString();
        } else {
            throw new Error('Invalid response format');
        }
        
    } catch (error) {
        console.error('Error fetching visitor count:', error);
        counterElement.textContent = 'Error loading count';
        
        // Optional: Show a user-friendly message
        counterElement.title = 'Could not load visitor count. Please try again later.';
    }
}

// Function to format large numbers
function formatCount(count) {
    if (count >= 1000000) {
        return (count / 1000000).toFixed(1) + 'M';
    } else if (count >= 1000) {
        return (count / 1000).toFixed(1) + 'K';
    }
    return count.toString();
}

// Initialize counter when page loads
document.addEventListener('DOMContentLoaded', function() {
    updateVisitorCount();
});

// Optional: Add retry logic for failed requests
async function updateVisitorCountWithRetry(maxRetries = 3) {
    const counterElement = document.getElementById('visitor-count');
    
    for (let attempt = 1; attempt <= maxRetries; attempt++) {
        try {
            counterElement.textContent = 'Loading...';
            
            const response = await fetch(API_URL, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                mode: 'cors'
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            
            if (data.count !== undefined) {
                counterElement.textContent = data.count.toLocaleString();
                return; // Success, exit function
            } else {
                throw new Error('Invalid response format');
            }
            
        } catch (error) {
            console.error(`Attempt ${attempt} failed:`, error);
            
            if (attempt === maxRetries) {
                counterElement.textContent = 'Unavailable';
                counterElement.title = 'Visitor count temporarily unavailable';
            } else {
                // Wait before retrying (exponential backoff)
                await new Promise(resolve => setTimeout(resolve, 1000 * attempt));
            }
        }
    }
}
