document.addEventListener('DOMContentLoaded', function() {
    const loginBtn = document.getElementById('login-button');
    const registerBtn = document.getElementById('register-button');

    loginBtn.addEventListener('click', login);

    registerBtn?.addEventListener('click', (e) => login(e, true));

});

async function login(e, register=false) {
    e.preventDefault();

    const usernameInput = document.getElementById('username');
    const passwordInput = document.getElementById('password');

    const username = usernameInput.value;
    const password = passwordInput.value;
    const files    = JSON.parse(localStorage.getItem('files')) || [];
    const response = await fetch(register ? '/api/register' : '/api/login', {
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
            document.body.style.animation = 'fadeOut 1s forwards';
            document.body.addEventListener('animationend', function() {
                window.location.href = '/';
            });
        });
    } else {
        const data = await response.json();
        const errorContainer = document.getElementById('error-message');
        errorContainer.style.animation = 'shake 0.3s';
        errorContainer.innerText = data.message;
        errorContainer.addEventListener('animationend', () => {
            errorContainer.style.animation = '';
        });
    }
}