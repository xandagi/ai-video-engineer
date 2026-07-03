document.addEventListener('DOMContentLoaded', () => {
    // --- Theme Management ---
    const themeToggleBtn = document.getElementById('darkModeToggle');
    const moonIcon = document.getElementById('moonIcon');
    const sunIcon = document.getElementById('sunIcon');
    
    // Check saved theme or system preference
    const savedTheme = localStorage.getItem('theme');
    const systemPrefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    
    if (savedTheme === 'dark' || (!savedTheme && systemPrefersDark)) {
        document.body.setAttribute('data-theme', 'dark');
        moonIcon.style.display = 'none';
        sunIcon.style.display = 'block';
    }

    themeToggleBtn.addEventListener('click', () => {
        const currentTheme = document.body.getAttribute('data-theme');
        if (currentTheme === 'dark') {
            document.body.removeAttribute('data-theme');
            localStorage.setItem('theme', 'light');
            moonIcon.style.display = 'block';
            sunIcon.style.display = 'none';
        } else {
            document.body.setAttribute('data-theme', 'dark');
            localStorage.setItem('theme', 'dark');
            moonIcon.style.display = 'none';
            sunIcon.style.display = 'block';
        }
    });

    // --- API Health Polling ---
    const healthIndicator = document.getElementById('apiHealthIndicator');
    
    async function checkApiHealth() {
        try {
            const response = await fetch('/api/status');
            if (response.ok) {
                const data = await response.json();
                healthIndicator.innerHTML = `<span class="status-dot online"></span> API Status: ${data.status.toUpperCase()}`;
            } else {
                healthIndicator.innerHTML = `<span class="status-dot offline"></span> API Status: ERROR`;
            }
        } catch (error) {
            healthIndicator.innerHTML = `<span class="status-dot offline"></span> API Status: OFFLINE`;
        }
    }
    
    // Initial check and poll every 30 seconds
    checkApiHealth();
    setInterval(checkApiHealth, 30000);

    // --- Video Generation Logic ---
    const generateBtn = document.getElementById('generateBtn');
    const btnText = generateBtn.querySelector('.btn-text');
    const loader = generateBtn.querySelector('.loader');
    
    const resultsArea = document.getElementById('resultsArea');
    const errorBanner = document.getElementById('errorBanner');
    const errorMessage = document.getElementById('errorMessage');
    
    generateBtn.addEventListener('click', async () => {
        const topic = document.getElementById('topicInput').value.trim();
        const primaryKey = document.getElementById('primaryApiKey').value.trim();
        const backupKey = document.getElementById('backupApiKey').value.trim();
        const language = document.getElementById('languageSelect').value;
        const uploadDrive = document.getElementById('uploadDrive').checked;
        const publishYoutube = document.getElementById('publishYoutube').checked;

        if (!topic) {
            showError("Please enter a scientific topic.");
            return;
        }

        // Reset UI
        errorBanner.style.display = 'none';
        resultsArea.style.display = 'none';
        
        // Set Loading State
        generateBtn.disabled = true;
        btnText.style.display = 'none';
        loader.style.display = 'block';

        try {
            const response = await fetch('/api/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    topic: topic,
                    language: language,
                    primary_api_key: primaryKey,
                    backup_api_key: backupKey,
                    upload_drive: uploadDrive,
                    publish_youtube: publishYoutube
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || "An error occurred during generation.");
            }

            // Success UI Update
            resultsArea.style.display = 'block';
            
            // Badge
            document.getElementById('usedApiBadge').textContent = `Used: ${data.used_api} API`;
            
            // Download Link
            document.getElementById('downloadLink').href = data.video_url;
            
            // Integration Status
            const intList = document.getElementById('integrationList');
            intList.innerHTML = `
                <li><strong>Google Drive:</strong> ${data.integrations.drive}</li>
                <li><strong>YouTube:</strong> ${data.integrations.youtube}</li>
            `;
            
            // Storyboard
            document.getElementById('storyboardCode').textContent = JSON.stringify(data.storyboard, null, 2);
            
        } catch (error) {
            showError(error.message);
        } finally {
            // Reset Loading State
            generateBtn.disabled = false;
            btnText.style.display = 'block';
            loader.style.display = 'none';
        }
    });

    function showError(message) {
        errorBanner.style.display = 'block';
        errorMessage.textContent = message;
    }
});
