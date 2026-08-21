const API_BASE = 'http://localhost:8000/api';

let currentUser = null;
let authToken = localStorage.getItem('authToken') || null;

// ==================== API Helpers ====================

async function apiCall(method, path, body = null) {
    const headers = { 'Content-Type': 'application/json' };
    if (authToken) headers['Authorization'] = `Bearer ${authToken}`;
    const options = { method, headers };
    if (body) options.body = JSON.stringify(body);
    try {
        const response = await fetch(`${API_BASE}${path}`, options);
        if (response.status === 204) return null;
        const data = await response.json();
        if (!response.ok) {
            if (response.status === 401) {
                authToken = null;
                currentUser = null;
                localStorage.removeItem('authToken');
                document.getElementById('loginPage').classList.remove('hidden');
                document.getElementById('mainApp').classList.add('hidden');
                throw new Error('Session expired. Please login again.');
            }
            throw new Error(data.detail || 'Request failed');
        }
        return data;
    } catch (error) {
        if (error.message.includes('Session expired')) throw error;
        if (error.message === 'Failed to fetch') throw new Error('Cannot connect to server. Is the backend running?');
        throw error;
    }
}

// ==================== Auth ====================

async function login() {
    const username = document.getElementById('loginUsername').value;
    const password = document.getElementById('loginPassword').value;
    const errorEl = document.getElementById('loginError');
    if (!username || !password) { errorEl.textContent = 'Please enter username and password'; errorEl.classList.remove('hidden'); return; }
    try {
        const data = await apiCall('POST', '/auth/login', { username, password });
        authToken = data.access_token;
        localStorage.setItem('authToken', authToken);
        currentUser = await apiCall('GET', '/auth/me');
        showMainApp();
        errorEl.classList.add('hidden');
    } catch (error) { errorEl.textContent = error.message; errorEl.classList.remove('hidden'); }
}

async function register() {
    const username = document.getElementById('regUsername').value;
    const email = document.getElementById('regEmail').value;
    const password = document.getElementById('regPassword').value;
    const errorEl = document.getElementById('regError');
    if (!username || !email || !password) { errorEl.textContent = 'Please fill all fields'; errorEl.classList.remove('hidden'); return; }
    try {
        await apiCall('POST', '/auth/register', { username, email, password });
        errorEl.textContent = 'Registration successful! Please login.';
        errorEl.style.color = '#28a745';
        errorEl.classList.remove('hidden');
        setTimeout(() => showLogin(), 1500);
    } catch (error) { errorEl.textContent = error.message; errorEl.style.color = '#dc3545'; errorEl.classList.remove('hidden'); }
}

function logout() {
    authToken = null; currentUser = null;
    localStorage.removeItem('authToken');
    document.getElementById('loginPage').classList.remove('hidden');
    document.getElementById('mainApp').classList.add('hidden');
    document.getElementById('loginUsername').value = '';
    document.getElementById('loginPassword').value = '';
}

// ==================== UI Helpers ====================

function showLogin() { document.getElementById('loginForm').classList.remove('hidden'); document.getElementById('registerForm').classList.add('hidden'); document.getElementById('loginError').classList.add('hidden'); }
function showRegister() { document.getElementById('loginForm').classList.add('hidden'); document.getElementById('registerForm').classList.remove('hidden'); document.getElementById('regError').classList.add('hidden'); }

function showMainApp() {
    document.getElementById('loginPage').classList.add('hidden');
    document.getElementById('mainApp').classList.remove('hidden');
    document.getElementById('currentUser').textContent = currentUser.username;
    const badge = document.getElementById('roleBadge');
    badge.textContent = currentUser.role.toUpperCase();
    badge.className = 'role-badge' + (currentUser.role === 'admin' ? ' admin' : '');
    if (currentUser.role === 'admin') {
        document.getElementById('adminTabs').classList.remove('hidden');
        document.getElementById('userTabs').classList.add('hidden');
        showTab('adminDashboard');
    } else {
        document.getElementById('adminTabs').classList.add('hidden');
        document.getElementById('userTabs').classList.remove('hidden');
        showTab('userBooks');
    }
}

function showTab(tabId) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
    document.getElementById(tabId).classList.remove('hidden');
    document.querySelectorAll('.tab').forEach(el => el.classList.remove('active'));
    const tabMap = {
        'adminDashboard': 'Dashboard', 'adminBooks': 'Books', 'adminUsers': 'Users',
        'adminBorrowings': 'Borrowings', 'adminFines': 'Fines', 'adminReservations': 'Reservations',
        'userBooks': 'Books', 'userMyBorrowings': 'My Borrowings', 'userMyReservations': 'My Reservations', 'userMyFines': 'My Fines'
    };
    const tabs = currentUser.role === 'admin' ? document.getElementById('adminTabs') : document.getElementById('userTabs');
    tabs.querySelectorAll('.tab').forEach(el => { if (el.textContent === tabMap[tabId]) el.classList.add('active'); });
    loadTabData(tabId);
}

function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
}

function formatDate(dateStr) {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
}

function formatDateTime(dateStr) {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleString('en-US', { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

function escapeHtml(str) {
    if (!str) return '';
    return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#039;');
}

// ==================== Data Loading ====================

async function loadTabData(tabId) {
    const loaders = {
        adminDashboard: loadDashboard, adminBooks: loadAdminBooks, adminUsers: loadAdminUsers,
        adminBorrowings: loadAdminBorrowings, adminFines: loadAdminFines, adminReservations: loadAdminReservations,
        userBooks: loadUserBooks, userMyBorrowings: loadUserBorrowings, userMyReservations: loadUserReservations, userMyFines: loadUserFines
    };
    if (loaders[tabId]) await loaders[tabId]();
}

// ==================== Admin Dashboard ====================

async function loadDashboard() {
    try {
        const stats = await apiCall('GET', '/dashboard/stats');
        document.getElementById('statsGrid').innerHTML = `
            <div class="stat-card"><div class="number">${stats.total_books}</div><div class="label">Total Books</div></div>
            <div class="stat-card"><div class="number">${stats.available_copies}/${stats.total_copies}</div><div class="label">Available / Total Copies</div></div>
            <div class="stat-card"><div class="number">${stats.total_users}</div><div class="label">Users</div></div>
            <div class="stat-card"><div class="number">${stats.active_borrowings}</div><div class="label">Active Borrows</div></div>
            <div class="stat-card"><div class="number" style="color:${stats.overdue_borrowings > 0 ? '#dc3545' : '#28a745'}">${stats.overdue_borrowings}</div><div class="label">Overdue</div></div>
            <div class="stat-card"><div class="number">₹${stats.unpaid_fines}</div><div class="label">Unpaid Fines</div></div>
            <div class="stat-card"><div class="number">₹${stats.total_fines}</div><div class="label">Total Fines</div></div>
        `;
        const popularCard = document.getElementById('popularBooksCard');
        const popularList = document.getElementById('popularBooksList');
        if (stats.popular_books && stats.popular_books.length > 0) {
            popularCard.style.display = 'block';
            popularList.innerHTML = stats.popular_books.map(p => `<li><span>${escapeHtml(p.title)} — ${escapeHtml(p.author)}</span><span style="color:#667eea;font-weight:600">${p.borrow_count} borrows</span></li>`).join('');
        } else { popularCard.style.display = 'none'; }
    } catch (error) { showToast('Failed to load dashboard: ' + error.message, 'error'); }
}

// ==================== Admin Books ====================

let allAdminBooks = [];

async function loadAdminBooks() {
    try { allAdminBooks = await apiCall('GET', '/books/'); renderAdminBooks(allAdminBooks); } catch (error) { showToast('Failed to load books: ' + error.message, 'error'); }
}

function renderAdminBooks(books) {
    const tbody = document.querySelector('#adminBooksTable tbody');
    if (books.length === 0) { tbody.innerHTML = '<tr><td colspan="7" class="empty-state">No books found</td></tr>'; return; }
    tbody.innerHTML = books.map(b => `<tr><td>${b.id}</td><td>${escapeHtml(b.title)}</td><td>${escapeHtml(b.author)}</td><td>${escapeHtml(b.genre)}</td><td>${b.total_copies}</td><td>${b.available_copies}</td><td><button class="btn btn-secondary btn-sm" onclick="editBook(${b.id})">Edit</button> <button class="btn btn-danger btn-sm" onclick="deleteBook(${b.id})">Delete</button></td></tr>`).join('');
}

function searchAdminBooks() {
    const q = document.getElementById('adminBookSearch').value.toLowerCase();
    renderAdminBooks(allAdminBooks.filter(b => b.title.toLowerCase().includes(q) || b.author.toLowerCase().includes(q) || b.genre.toLowerCase().includes(q)));
}

function showAddBookModal() {
    document.getElementById('bookModalTitle').textContent = 'Add Book';
    document.getElementById('editBookId').value = '';
    ['bookTitle','bookAuthor','bookGenre','bookIsbn'].forEach(id => document.getElementById(id).value = '');
    document.getElementById('bookCopies').value = '1';
    document.getElementById('bookModal').classList.remove('hidden');
}

function editBook(bookId) {
    const b = allAdminBooks.find(x => x.id === bookId); if (!b) return;
    document.getElementById('bookModalTitle').textContent = 'Edit Book';
    document.getElementById('editBookId').value = b.id;
    document.getElementById('bookTitle').value = b.title;
    document.getElementById('bookAuthor').value = b.author;
    document.getElementById('bookGenre').value = b.genre;
    document.getElementById('bookIsbn').value = b.isbn || '';
    document.getElementById('bookCopies').value = b.total_copies;
    document.getElementById('bookModal').classList.remove('hidden');
}

function closeBookModal() { document.getElementById('bookModal').classList.add('hidden'); }

async function saveBook() {
    const editId = document.getElementById('editBookId').value;
    const bookData = { title: document.getElementById('bookTitle').value, author: document.getElementById('bookAuthor').value, genre: document.getElementById('bookGenre').value, isbn: document.getElementById('bookIsbn').value || null, total_copies: parseInt(document.getElementById('bookCopies').value) || 1 };
    if (!bookData.title || !bookData.author || !bookData.genre) { showToast('Title, author, and genre are required', 'error'); return; }
    try {
        if (editId) { await apiCall('PUT', `/books/${editId}`, bookData); showToast('Book updated'); }
        else { await apiCall('POST', '/books/', bookData); showToast('Book added'); }
        closeBookModal(); loadAdminBooks();
    } catch (error) { showToast(error.message, 'error'); }
}

async function deleteBook(bookId) {
    if (!confirm('Are you sure you want to delete this book?')) return;
    try { await apiCall('DELETE', `/books/${bookId}`); showToast('Book deleted'); loadAdminBooks(); } catch (error) { showToast(error.message, 'error'); }
}

// ==================== Admin Users ====================

async function loadAdminUsers() {
    try {
        const users = await apiCall('GET', '/users/');
        const tbody = document.querySelector('#adminUsersTable tbody');
        tbody.innerHTML = users.map(u => `<tr><td>${u.id}</td><td>${escapeHtml(u.username)}</td><td>${escapeHtml(u.email)}</td><td><span class="status-badge ${u.role === 'admin' ? 'status-overdue' : 'status-available'}">${u.role}</span></td><td>${u.is_active ? '<span class="status-badge status-active">Active</span>' : '<span class="status-badge status-cancelled">Inactive</span>'}</td><td>${u.role !== 'admin' ? (u.is_active ? `<button class="btn btn-danger btn-sm" onclick="toggleUserActivation(${u.id}, 0)">Deactivate</button>` : `<button class="btn btn-success btn-sm" onclick="toggleUserActivation(${u.id}, 1)">Activate</button>`) : '-'}</td></tr>`).join('');
    } catch (error) { showToast('Failed to load users: ' + error.message, 'error'); }
}

async function toggleUserActivation(userId, active) {
    try { await apiCall('PUT', `/users/${userId}/activate`, { is_active: active }); showToast(active ? 'User activated' : 'User deactivated'); loadAdminUsers(); } catch (error) { showToast(error.message, 'error'); }
}

// ==================== Admin Borrowings ====================

async function loadAdminBorrowings() {
    try {
        const borrowings = await apiCall('GET', '/borrowings/');
        const tbody = document.querySelector('#adminBorrowingsTable tbody');
        if (borrowings.length === 0) { tbody.innerHTML = '<tr><td colspan="7" class="empty-state">No borrowings</td></tr>'; return; }
        tbody.innerHTML = borrowings.map(b => `<tr><td>${b.id}</td><td>${b.user_id}</td><td>${escapeHtml(b.book_title || b.book_id)}</td><td>${formatDate(b.borrow_date)}</td><td>${formatDate(b.due_date)}</td><td>${formatDate(b.return_date)}</td><td><span class="status-badge status-${b.status}">${b.status}</span></td></tr>`).join('');
    } catch (error) { showToast('Failed to load borrowings: ' + error.message, 'error'); }
}

// ==================== Admin Fines ====================

async function loadAdminFines() {
    try {
        const fines = await apiCall('GET', '/fines/');
        const tbody = document.querySelector('#adminFinesTable tbody');
        if (fines.length === 0) { tbody.innerHTML = '<tr><td colspan="7" class="empty-state">No fines</td></tr>'; return; }
        tbody.innerHTML = fines.map(f => `<tr><td>${f.id}</td><td>${escapeHtml(f.username || f.user_id)}</td><td>${escapeHtml(f.book_title || '-')}</td><td>₹${f.amount}</td><td>${escapeHtml(f.reason || '-')}</td><td><span class="status-badge ${f.paid ? 'status-paid' : 'status-unpaid'}">${f.paid ? 'Paid' : 'Unpaid'}</span></td><td>${!f.paid ? `<button class="btn btn-success btn-sm" onclick="payFine(${f.id})">Mark Paid</button>` : '-'}</td></tr>`).join('');
    } catch (error) { showToast('Failed to load fines: ' + error.message, 'error'); }
}

async function payFine(fineId) {
    try { await apiCall('POST', `/fines/${fineId}/pay`); showToast('Fine marked as paid'); loadAdminFines(); loadUserFines(); } catch (error) { showToast(error.message, 'error'); }
}

// ==================== Admin Reservations ====================

async function loadAdminReservations() {
    try {
        const reservations = await apiCall('GET', '/reservations/');
        const tbody = document.querySelector('#adminReservationsTable tbody');
        if (reservations.length === 0) { tbody.innerHTML = '<tr><td colspan="6" class="empty-state">No reservations</td></tr>'; return; }
        tbody.innerHTML = reservations.map(r => `<tr><td>${r.id}</td><td>${escapeHtml(r.username || r.user_id)}</td><td>${escapeHtml(r.book_title || r.book_id)}</td><td>#${r.queue_position}</td><td><span class="status-badge status-${r.status}">${r.status}</span></td><td>${formatDateTime(r.created_at)}</td></tr>`).join('');
    } catch (error) { showToast('Failed to load reservations: ' + error.message, 'error'); }
}

// ==================== User Books ====================

let allUserBooks = [];

async function loadUserBooks() {
    try { allUserBooks = await apiCall('GET', '/books/'); renderUserBooks(allUserBooks); } catch (error) { showToast('Failed to load books: ' + error.message, 'error'); }
}

function renderUserBooks(books) {
    const tbody = document.querySelector('#userBooksTable tbody');
    if (books.length === 0) { tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No books found</td></tr>'; return; }
    tbody.innerHTML = books.map(b => `<tr><td>${escapeHtml(b.title)}</td><td>${escapeHtml(b.author)}</td><td>${escapeHtml(b.genre)}</td><td><span class="status-badge ${b.available_copies > 0 ? 'status-available' : 'status-unavailable'}">${b.available_copies}/${b.total_copies}</span></td><td>${b.available_copies > 0 ? `<button class="btn btn-primary btn-sm" onclick="borrowBook(${b.id})">Borrow</button>` : `<button class="btn btn-warning btn-sm" onclick="reserveBook(${b.id})">Reserve</button>`}</td></tr>`).join('');
}

function searchUserBooks() {
    const q = document.getElementById('userBookSearch').value.toLowerCase();
    renderUserBooks(allUserBooks.filter(b => b.title.toLowerCase().includes(q) || b.author.toLowerCase().includes(q) || b.genre.toLowerCase().includes(q)));
}

async function borrowBook(bookId) {
    try { await apiCall('POST', '/borrowings/', { book_id: bookId }); showToast('Book borrowed!'); loadUserBooks(); } catch (error) { showToast(error.message, 'error'); }
}

async function reserveBook(bookId) {
    try { await apiCall('POST', '/reservations/', { book_id: bookId }); showToast('Book reserved!'); loadUserBooks(); } catch (error) { showToast(error.message, 'error'); }
}

// ==================== User Borrowings ====================

async function loadUserBorrowings() {
    try {
        const borrowings = await apiCall('GET', '/borrowings/my');
        const tbody = document.querySelector('#userBorrowingsTable tbody');
        if (borrowings.length === 0) { tbody.innerHTML = '<tr><td colspan="6" class="empty-state">No borrowings yet</td></tr>'; return; }
        tbody.innerHTML = borrowings.map(b => `<tr><td>${escapeHtml(b.book_title || b.book_id)}</td><td>${formatDate(b.borrow_date)}</td><td>${formatDate(b.due_date)}</td><td>${formatDate(b.return_date)}</td><td><span class="status-badge status-${b.status}">${b.status}</span></td><td>${b.status === 'active' ? `<button class="btn btn-success btn-sm" onclick="returnBook(${b.id})">Return</button>` : '-'}</td></tr>`).join('');
    } catch (error) { showToast('Failed to load borrowings: ' + error.message, 'error'); }
}

async function returnBook(borrowingId) {
    try { await apiCall('POST', `/borrowings/${borrowingId}/return`); showToast('Book returned!'); loadUserBorrowings(); loadUserBooks(); } catch (error) { showToast(error.message, 'error'); }
}

// ==================== User Reservations ====================

async function loadUserReservations() {
    try {
        const reservations = await apiCall('GET', '/reservations/my');
        const tbody = document.querySelector('#userReservationsTable tbody');
        if (reservations.length === 0) { tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No reservations</td></tr>'; return; }
        tbody.innerHTML = reservations.map(r => `<tr><td>${escapeHtml(r.book_title || r.book_id)}</td><td>#${r.queue_position}</td><td><span class="status-badge status-${r.status}">${r.status}</span></td><td>${formatDateTime(r.created_at)}</td><td>${r.status === 'waiting' ? `<button class="btn btn-danger btn-sm" onclick="cancelReservation(${r.id})">Cancel</button>` : '-'}</td></tr>`).join('');
    } catch (error) { showToast('Failed to load reservations: ' + error.message, 'error'); }
}

async function cancelReservation(reservationId) {
    try { await apiCall('DELETE', `/reservations/${reservationId}`); showToast('Reservation cancelled'); loadUserReservations(); } catch (error) { showToast(error.message, 'error'); }
}

// ==================== User Fines ====================

async function loadUserFines() {
    try {
        const fines = await apiCall('GET', '/fines/my');
        const tbody = document.querySelector('#userFinesTable tbody');
        if (fines.length === 0) { tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No fines</td></tr>'; return; }
        tbody.innerHTML = fines.map(f => `<tr><td>${escapeHtml(f.book_title || '-')}</td><td>₹${f.amount}</td><td>${escapeHtml(f.reason || '-')}</td><td><span class="status-badge ${f.paid ? 'status-paid' : 'status-unpaid'}">${f.paid ? 'Paid' : 'Unpaid'}</span></td><td>${!f.paid ? `<button class="btn btn-success btn-sm" onclick="payFine(${f.id})">Pay</button>` : '-'}</td></tr>`).join('');
    } catch (error) { showToast('Failed to load fines: ' + error.message, 'error'); }
}

// ==================== Session Restore & Enter Key ====================

// Auto-restore session on page load
(async function restoreSession() {
    if (authToken) {
        try {
            currentUser = await apiCall('GET', '/auth/me');
            showMainApp();
        } catch {
            // Token invalid/expired — clear it
            authToken = null;
            localStorage.removeItem('authToken');
        }
    }
})();

// Enter key support for login/register forms
document.addEventListener('keydown', function(e) {
    if (e.key === 'Enter') {
        const loginPage = document.getElementById('loginPage');
        if (loginPage && !loginPage.classList.contains('hidden')) {
            const loginForm = document.getElementById('loginForm');
            const registerForm = document.getElementById('registerForm');
            if (!loginForm.classList.contains('hidden')) {
                login();
            } else if (!registerForm.classList.contains('hidden')) {
                register();
            }
        }
    }
});
