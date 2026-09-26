/*!
 * Matrix Dashboard - JavaScript Main
 * Initialization, sidebar navigation, page loading, stats updates
 */

document.addEventListener('DOMContentLoaded', function() {
  // Initialize Matrix code rain background
  initMatrixBackground();

  // Sidebar navigation
  initSidebar();

  // Page loading
  initPages();

  // Stats update
  updateStats();

  // Status indicator
  initStatus();
});

/* Matrix Code Rain Background */
function initMatrixBackground() {
  const canvas = document.getElementById('matrixCanvas');
  if (!canvas) return;
  
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  // Resize canvas to fill parent
  function resizeCanvas() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }
  resizeCanvas();
  window.addEventListener('resize', resizeCanvas);

  // Matrix characters (Cyrillic + Latin + numbers)
  const chars = 'アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz';
  const charsArray = chars.split('');

  // Font size and column calculation
  const fontSize = 16;
  const columns = Math.floor(canvas.width / fontSize);
  const drops = [];

  // Initialize drop positions
  for (let x = 0; x < columns; x++) {
    drops[x] = Math.random() * canvas.height;
  }

  // Draw the matrix rain
  function draw() {
    // Semi-transparent overlay for trailing effect
    ctx.fillStyle = 'rgba(10, 14, 20, 0.1)';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Green Matrix color
    ctx.fillStyle = '#00ff88';
    ctx.font = `${fontSize}px 'Courier New', monospace`;

    // Loop over all columns
    for (let i = 0; i < drops.length; i++) {
      // Random character from pool
      const text = charsArray[Math.floor(Math.random() * charsArray.length)];
      
      // Draw character at current position
      ctx.fillText(text, i * fontSize, drops[i]);

      // Move drop down; reset if off-screen
      if (drops[i] > canvas.height && Math.random() > 0.975) {
        drops[i] = 0;
      }
      drops[i] += fontSize / 4;  // Speed of descent
    }
  }

  // Start animation loop (approx 60fps with 35ms interval)
  setInterval(draw, 35);
}

/* Sidebar Navigation */
function initSidebar() {
  const navItems = document.querySelectorAll('.nav-item');
  const pageSections = document.querySelectorAll('.main > div');

  navItems.forEach(item => {
    item.addEventListener('click', function() {
      // Remove active class from all nav items
      navItems.forEach(i => i.classList.remove('active'));
      
      // Add active class to clicked item
      this.classList.add('active');
      
      // Get page name from data attribute
      const page = this.dataset.page;
      
      // Hide all page sections
      pageSections.forEach(section => section.style.display = 'none');
      
      // Show the corresponding page section
      const activeSection = document.getElementById(page + '-section');
      if (activeSection) {
        activeSection.style.display = 'block';
      }
    });
  });
}

/* Page Loading */
function initPages() {
  // Show default dashboard section on load
  const dashboardSection = document.getElementById('dashboard-section');
  if (dashboardSection) {
    dashboardSection.style.display = 'block';
  }
}

/* Cards Initialization */
function initCards() {
  const cards = document.querySelectorAll('.card');
  
  cards.forEach(card => {
    card.addEventListener('mouseenter', function() {
      this.style.transform = 'translateY(-2px)';
      this.style.boxShadow = '0 8px 32px rgba(0, 0, 0, 0.4)';
    });
    
    card.addEventListener('mouseleave', function() {
      this.style.transform = '';
      this.style.boxShadow = '';
    });
  });
}

/* Status Indicator */
function initStatus() {
  const statusDot = document.querySelector('.status-dot');
  if (statusDot) {
    statusDot.style.animation = 'pulseStatus 2s ease-in-out infinite';
  }
}

/* Stats Update */
function updateStats() {
  // Simulated stats - fetch from API in real implementation
  const stats = [
    { value: '47', label: 'Active Peers', trend: 'up', icon: 'green' },
    { value: '12', label: 'Transport Layers', trend: 'up', icon: 'cyan' },
    { value: '3', label: 'Active Connections', trend: 'up', icon: 'green' },
    { value: '99.8', label: 'Uptime', trend: 'up', icon: 'cyan' }
  ];

  const statsGrid = document.querySelector('.stats-grid');
  if (!statsGrid) return;

  // Clear existing stats
  statsGrid.innerHTML = '';

  // Create stat cards dynamically
  stats.forEach((stat, index) => {
    const statCard = document.createElement('div');
    statCard.className = 'stat-card';
    
    const iconClass = stat.icon === 'green' ? 'stat-icon green' : 'stat-icon cyan';
    
    statCard.innerHTML = `
      <div class="${iconClass}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M12 2L2 7l10 5 10-5-10-5z"/>
          <path d="M2 17l10 5 10-5"/>
          <path d="M2 12l10 5 10-5"/>
        </svg>
      </div>
      <div>
        <div class="stat-value">${stat.value}</div>
        <div class="stat-label">${stat.label}</div>
      </div>
      <div class="stat-trend ${stat.trend === 'up' ? 'up' : 'down'}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"/></svg>
        <span>${stat.trend === 'up' ? '+' : '-'}</span> 5%
      </div>
    `;
    
    statsGrid.appendChild(statCard);
  });
}