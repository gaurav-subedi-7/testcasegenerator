document.addEventListener('DOMContentLoaded', () => {
    // Auth Check
    const path = window.location.pathname;
    if (!path.endsWith('index.html') && !path.endsWith('/') && !path.includes('index')) {
        const token = localStorage.getItem('jwt_token');
        if (!token) {
            window.location.href = 'index.html';
            return;
        }
    }

    // Layout Injector
    const appContainer = document.querySelector('.app-container');
    if (appContainer && !appContainer.classList.contains('login-page')) {
        injectSidebar(appContainer);
        
        const mainContent = document.querySelector('.main-content');
        if (mainContent) {
            injectTopbar(mainContent);
            injectFooter(mainContent);
        }
    }
});

function injectSidebar(container) {
    const currentPage = window.location.pathname.split('/').pop() || 'dashboard.html';
    
    const sidebarHtml = `
        <div class="sidebar" id="sidebar">
            <div class="sidebar-header">
                <div class="sidebar-logo">
                    <i class="fas fa-layer-group"></i> QA Engine
                </div>
                <button class="toggle-btn" onclick="toggleSidebar()">
                    <i class="fas fa-bars"></i>
                </button>
            </div>
            <div class="sidebar-nav">
                <a href="dashboard.html" class="nav-item ${currentPage === 'dashboard.html' ? 'active' : ''}">
                    <i class="fas fa-chart-pie"></i> <span>Dashboard</span>
                </a>
                <a href="uat.html" class="nav-item ${currentPage === 'uat.html' ? 'active' : ''}">
                    <i class="fas fa-file-invoice"></i> <span>UAT Generator</span>
                </a>
                <a href="story.html" class="nav-item ${currentPage === 'story.html' ? 'active' : ''}">
                    <i class="fas fa-book-open"></i> <span>Story Generator</span>
                </a>
                <a href="jira.html" class="nav-item ${currentPage === 'jira.html' ? 'active' : ''}">
                    <i class="fab fa-jira"></i> <span>Jira Generator</span>
                </a>
                <a href="history.html" class="nav-item ${currentPage === 'history.html' ? 'active' : ''}">
                    <i class="fas fa-history"></i> <span>History</span>
                </a>
                <a href="config.html" class="nav-item ${currentPage === 'config.html' ? 'active' : ''}">
                    <i class="fas fa-cog"></i> <span>Configuration</span>
                </a>
            </div>
        </div>
    `;

    container.insertAdjacentHTML('afterbegin', sidebarHtml);
}

function injectTopbar(mainContent) {
    const titleElements = {
        'dashboard.html': 'Dashboard',
        'uat.html': 'UAT Test Case Generator',
        'story.html': 'Story/Feature Test Case Generator',
        'jira.html': 'Jira Test Case Generator',
        'history.html': 'Generation History',
        'config.html': 'System Configuration'
    };
    
    const currentPage = window.location.pathname.split('/').pop() || 'dashboard.html';
    const pageTitle = titleElements[currentPage] || 'FirstFintech QA Engine';

    const topbarHtml = `
        <div class="topbar">
            <div class="page-title">${pageTitle}</div>
            <div class="user-profile">
                <div class="user-info" style="text-align: right;">
                    <span class="user-name">Gaurav Subedi</span>
                    <span class="user-role">Administrator</span>
                </div>
                <div class="avatar">GS</div>
                <button onclick="logout()" class="btn btn-secondary" style="margin-left: 12px; padding: 8px;" title="Logout">
                    <i class="fas fa-sign-out-alt" style="margin: 0"></i>
                </button>
            </div>
        </div>
    `;

    mainContent.insertAdjacentHTML('afterbegin', topbarHtml);
}

function injectFooter(mainContent) {
    const footerHtml = `
        <footer class="footer">
            &copy; ${new Date().getFullYear()} FirstFintech QA Engine. Developed by Gaurav Subedi.
        </footer>
    `;
    mainContent.insertAdjacentHTML('beforeend', footerHtml);
}

window.toggleSidebar = function() {
    const sidebar = document.getElementById('sidebar');
    if(sidebar) {
        sidebar.classList.toggle('collapsed');
    }
};

window.logout = function() {
    localStorage.removeItem('jwt_token');
    window.location.href = 'index.html';
};

window.exportTableToExcel = function(tableId, filename = '') {
    if (typeof XLSX === 'undefined') {
        alert('SheetJS (XLSX) is not loaded.');
        return;
    }
    const table = document.getElementById(tableId);
    if (!table) return;
    
    const ws = XLSX.utils.table_to_sheet(table);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, "Test Cases");
    
    XLSX.writeFile(wb, filename ? filename + '.xlsx' : 'TestCases.xlsx');
};

window.showError = function(message) {
    const alertBox = document.getElementById('errorAlert');
    if (alertBox) {
        alertBox.textContent = message;
        alertBox.style.display = 'block';
        setTimeout(() => alertBox.style.display = 'none', 5000);
    } else {
        alert(message);
    }
}
