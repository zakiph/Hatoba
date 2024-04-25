document.addEventListener('DOMContentLoaded', function() {
    // dark mode

    const darkMode = window.matchMedia('(prefers-color-scheme: dark)');
    const darkBtn = document.querySelector('#dark-mode-toggle input');

    function handleDarkMode(e) {
        if (e.matches) {
            document.body.classList.add('dark-mode');
            darkBtn.checked = true;
        } else {
            document.body.classList.remove('dark-mode');
            darkBtn.checked = false;
        }
    }

    handleDarkMode(darkMode);
    darkMode.addEventListener('change', handleDarkMode);

    darkBtn.addEventListener('change', function() {
        if (darkBtn.checked) {
            document.body.classList.add('dark-mode');
            localStorage.setItem('darkMode', 'true');
        } else {
            document.body.classList.remove('dark-mode');
            localStorage.setItem('darkMode', 'false');
        }
    });

    if (localStorage.getItem('darkMode') === 'true') {
        darkBtn.checked = true;
        document.body.classList.add('dark-mode');
    } else if (localStorage.getItem('darkMode') === 'false') {
        darkBtn.checked = false;
        document.body.classList.remove('dark-mode');
    }

    if (localStorage.getItem('trueDarkMode') === 'true') {
        document.body.classList.add('darker-mode');
    }

    let holdTimer;
    let longPressOccurred = false;
    const darkBtnHold = document.querySelector('#dark-mode-toggle');

    function toggleTrueDarkMode() {
        longPressOccurred = true;
        const isTrueDarkMode = localStorage.getItem('trueDarkMode') === 'true';
        if (isTrueDarkMode) {
            localStorage.removeItem('trueDarkMode');
            document.body.classList.remove('darker-mode');
        } else {
            localStorage.setItem('trueDarkMode', 'true');
            document.body.classList.add('darker-mode');
        }
    }

    darkBtnHold.addEventListener('mousedown', function() {
        holdTimer = setTimeout(toggleTrueDarkMode, 1000);
    });

    // Clear the timer if the button is released early
    function clearHoldTimer() {
        clearTimeout(holdTimer);
        if (!longPressOccurred) { // Reset the flag if the button wasn't held long enough
            longPressOccurred = false;
        }
    }

    darkBtnHold.addEventListener('mouseup', clearHoldTimer);
    darkBtnHold.addEventListener('mouseleave', clearHoldTimer); // Also consider mouse leaving the button area

    // For touch devices, ensure to prevent default to stop mobile browsers from handling touch events as clicks
    darkBtnHold.addEventListener('touchstart', function() {
        holdTimer = setTimeout(toggleTrueDarkMode, 1000);
    });

    darkBtnHold.addEventListener('touchend', clearHoldTimer);
    darkBtnHold.addEventListener('touchcancel', clearHoldTimer); // Handle the case where the touch is cancelled

    const hasTouchSupport = 'ontouchstart' in window || navigator.maxTouchPoints > 0 || navigator.msMaxTouchPoints > 0;

    darkBtnHold.addEventListener('click', function(e) {
        if (longPressOccurred) {
            if (hasTouchSupport) {
                darkBtn.preventDefault();
            } else {
                e.preventDefault();
            }
            longPressOccurred = false; // Reset the flag
        }
    });
});