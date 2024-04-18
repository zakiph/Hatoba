document.addEventListener('DOMContentLoaded', function() {
    const usernameInput = document.getElementById('username');
    const passwordInput = document.getElementById('password');

    const loginBtn = document.getElementById('login-button');
    const registerBtn = document.getElementById('register-button');

    const errorContainer = document.getElementById('error-message');

    loginBtn.addEventListener('click', async (e) => {
        e.preventDefault();

        const username = usernameInput.value;
        const password = passwordInput.value;
        const files    = JSON.parse(localStorage.getItem('files')) || [];
        const response = await fetch('/api/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ username, password, files}),
        });

        if (response.ok) {
            fetch('/api/list', {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            })
            .then((response) => response.json())
            .then((data) => {
                localStorage.setItem('files', JSON.stringify(data.files));
                localStorage.setItem('loggedIn', true);
                window.location.href = '/';
            });
        } else {
            const data = await response.json();
            errorContainer.style.animation = 'shake 0.3s';
            errorContainer.innerText = data.message;
            errorContainer.addEventListener('animationend', () => {
                errorContainer.style.animation = '';
            });
        }
    });

    registerBtn?.addEventListener('click', async (e) => {
        e.preventDefault();

        const username = usernameInput.value;
        const password = passwordInput.value;
        const files    = JSON.parse(localStorage.getItem('files')) || [];
        const response = await fetch('/api/register', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ username, password, files}),
        });

        if (response.ok) {
            fetch('/api/list', {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            })
            .then((response) => response.json())
            .then((data) => {
                localStorage.setItem('files', JSON.stringify(data.files));
                localStorage.setItem('loggedIn', true);
                window.location.href = '/';
            });
        } else {
            const data = await response.json();
            errorContainer.style.animation = 'shake 0.3s';
            errorContainer.innerText = data.message;
            errorContainer.addEventListener('animationend', () => {
                errorContainer.style.animation = '';
            });
        }
    });

});