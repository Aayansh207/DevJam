// auth.js - Include this in every protected page

const API_BASE_URL = "http://127.0.0.1:8000";

document.addEventListener("DOMContentLoaded", () => {
    checkAuth();
    displayUserName();
    setupLogout();
});

// 1. Check if user is logged in
function checkAuth() {
    const token = localStorage.getItem('access_token');
    
    if (!token) {
        // No token found, redirect to login
        window.location.href = 'login.html';
    }
    
    // Optional: You could verify token validity with an API call here if needed
}

// 2. Display User Name
function displayUserName() {
    const userName = localStorage.getItem('user_name');
    const userRole = localStorage.getItem('user_role');
    
    // Find elements with specific IDs and update them
    const nameElement = document.getElementById('display-name');
    const roleElement = document.getElementById('display-role');
    const welcomeElement = document.getElementById('welcome-message');

    if (nameElement && userName) nameElement.textContent = userName;
    if (roleElement && userRole) roleElement.textContent = userRole.toUpperCase();
    if (welcomeElement && userName) welcomeElement.textContent = `Welcome back, ${userName}`;
}

// 3. Handle Logout
function setupLogout() {
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', (e) => {
            e.preventDefault();
            logout();
        });
    }
}

// Global Logout Function
function logout() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('user_role');
    localStorage.removeItem('user_name');
    window.location.href = 'login.html';
}

// Helper for making authenticated API requests
async function authFetch(endpoint, options = {}) {
    const token = localStorage.getItem('access_token');
    
    const headers = {
        'Authorization': `Bearer ${token}`,
        ...options.headers
    };

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers
    });

    if (response.status === 401) {
        // Token expired or invalid
        logout();
        return null;
    }

    return response;
}