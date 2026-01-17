// auth.js - Master Authentication & Session Controller
const API_BASE_URL = "http://127.0.0.1:8000/api";

/**
 * 1. IMMEDIATE ROUTE PROTECTION
 * Prevents unauthorized users from seeing page content.
 */
(function protectRoute() {
    const token = localStorage.getItem('access_token');
    if (!token) {
        // Redirect to login if no token is found
        window.location.href = 'login.html';
    }
})();

document.addEventListener("DOMContentLoaded", () => {
    // Reveal the body only after the check passes (body is hidden by default in CSS)
    document.body.style.display = 'block'; 
    
    updateGlobalUI();
    setupGlobalLogout();
});

/**
 * 2. UNIVERSAL UI UPDATER
 * Populates user names and details across the dashboard and navbar.
 */
function updateGlobalUI() {
    const userName = localStorage.getItem('user_name') || 'Scholar';
    
    // Selectors match the IDs in your profile.html
    const navName = document.getElementById('nav-user-name');
    const welcomeMsg = document.getElementById('welcome-msg');
    
    if (navName) navName.textContent = `Welcome, ${userName}`;
    if (welcomeMsg) welcomeMsg.textContent = `Welcome back, ${userName}`;
}

/**
 * 3. LOGOUT LOGIC
 * Clears the session and redirects to the login portal.
 */
function setupGlobalLogout() {
    const logoutBtn = document.getElementById('logoutBtn'); // ID from profile.html navbar
    if (logoutBtn) {
        logoutBtn.addEventListener('click', (e) => {
            e.preventDefault();
            localStorage.clear(); 
            window.location.href = 'login.html';
        });
    }
}

/**
 * 4. SECURE DATA FETCHER (The authFetch Helper)
 * Use this for all API calls to ensure the Bearer token is sent.
 */
async function authFetch(endpoint, options = {}) {
    const token = localStorage.getItem('access_token');
    
    const defaultHeaders = {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
    };

    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            ...options,
            headers: { ...defaultHeaders, ...options.headers }
        });

        // If the token is expired or invalid (401), force a logout
        if (response.status === 401) {
            localStorage.clear();
            window.location.href = 'login.html';
            return null;
        }

        return await response.json();
    } catch (error) {
        console.error("Critical API Error:", error);
        return null;
    }
}