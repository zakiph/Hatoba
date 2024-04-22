document.addEventListener('DOMContentLoaded', function() {
    const uploadBtn = document.getElementById('upload-button');
    const fileInput = document.getElementById('file-input');
    const expirationInput = document.getElementById('expiration');
    const tableHeaders = document.querySelectorAll('#file-list th');
    var counter = 0;

    // Drag and drop events
    window.addEventListener('dragenter', (event) => {
        event.preventDefault();
        counter++;
        document.body.classList.add('dragover');
    });

    window.addEventListener('dragleave', (event) => {
        event.preventDefault();
        counter--;
        if (counter === 0) document.body.classList.remove('dragover');
    });

    window.addEventListener('dragover', (event) => {
        event.preventDefault();
    });

    window.addEventListener('drop', (event) => {
        event.preventDefault();
        document.body.classList.remove('dragover');
        counter = 0;
        handleFiles(event.dataTransfer.files);
    });

    // File input events
    uploadBtn.addEventListener('click', (event) => {
        event.preventDefault();
        fileInput.click();
    });

    const maxFileSize = document.getElementById('file-input').dataset.maxsize;
    fileInput.addEventListener('change', (event) => {
        // if file size is greater than maxFileSize, alert user and return
        if (maxFileSize) {
            for (let i = 0; i < event.target.files.length; i++) {
                if (event.target.files[i].size > maxFileSize) {
                    alert('File size must be less than ' + formatBytes(maxFileSize));
                    return;
                }
            }
        }
        handleFiles(event.target.files);
        event.target.value = '';
    });

    // store expiration in localStorage
    expirationInput.value = localStorage.getItem('expiration') || expirationInput.value;
    if (expirationInput.value === '') expirationInput.selectedIndex = 0;
    expirationInput.addEventListener('input', function() {
        localStorage.setItem('expiration', expirationInput.value);
    });

    // Table sorting
    tableHeaders.forEach((header, index) => {
        header.addEventListener('click', () => {
            header.classList.add('active');
            sortTable(index, header.classList.contains('desc'), header.dataset.format);
            header.classList.toggle('desc');
            tableHeaders.forEach((h, i) => {
                if (i !== index) h.classList.remove('active', 'desc');
            });
        });
    });

    const loginBtn = document.getElementById('to-login');
    const logoutBtn = document.getElementById('logout');

    loginBtn?.addEventListener('click', function() {
        document.body.style.animation = 'fadeOut 1s forwards';
        document.body.addEventListener('animationend', function() {
            window.location.href = '/login';
        });
    });

    logoutBtn?.addEventListener('click', function() {
        fetch('/api/logout', { method: 'POST' }).then(() => {
            localStorage.removeItem('files');
            localStorage.removeItem('loggedIn');
            document.body.style.animation = 'fadeOut 1s forwards';
            document.body.addEventListener('animationend', function() {
                window.location.href = '/';
            });
        });
    });

    // click table row to copy link
    document.querySelector('#file-list tbody').addEventListener('click', function(event) {
        var checked = document.querySelector('#delete-switch input').checked;
        if (event.shiftKey || checked) return;
        if (event.target.tagName === 'A') return;
        const row = event.target.closest('tr');
        if (!row) return;
        if (row.cells[2].classList.contains('error')) return;
        const filename = row.cells[0].querySelector('a')
        const url = window.location.origin + row.cells[0].firstChild.getAttribute('href');
        navigator.clipboard.writeText(url).then(() => {
            // show toast in filename cell then fade out
            row.cells[0].innerText = 'Copied!';
            setTimeout(() => {
                row.cells[0].innerHTML = '';
                row.cells[0].appendChild(filename);
            }, 1000);
        });
    });

    document.addEventListener('keydown', function(event) {
        if (event.key === 'Shift') {
            document.body.classList.add('shift');
        }
    });

    document.addEventListener('keyup', function(event) {
        if (event.key === 'Shift') {
            document.body.classList.remove('shift');
        }
    });

    // if shift key is held then delete file
    document.querySelector('#file-list tbody').addEventListener('click', function(event) {
        var checked = document.querySelector('#delete-switch input').checked;
        if (!event.shiftKey && !checked) return;
        const row = event.target.closest('tr');
        if (!row) return;
        if (row.querySelector('.timer.expired') || row.querySelector('td.error')) {row.remove(); return;}
        if (row.querySelector('progress')) {row.xhrObject.abort(); return;}
        const filename = row.dataset.filename;
        const password = JSON.parse(localStorage.getItem('files')).find(file => file.name === filename).password;
        fetch(`/api/delete`, { method: 'POST' , headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ filename: filename , password: password })}).then(response => {
            if (response.ok) {
                removeFile(filename);
                row.remove();
            } else {
                response.json().then(data => {
                    alert(data.message);
                });
            }
        });
    });

    // if not logged in, load files from localStorage
    if (!localStorage.getItem('loggedIn')) {
        const files = JSON.parse(localStorage.getItem('files')) || [];
        files.forEach(file => {
            const timer = document.getElementById('timer-template').content.querySelector('.timer').cloneNode(true);
            const fileRow = document.getElementById('file-list').querySelector('tbody').insertRow(-1);
            const fileCells = [fileRow.insertCell(0), fileRow.insertCell(1), fileRow.insertCell(2)];
            fileCells[0].appendChild(document.createElement('a'));
            fileCells[0].querySelector('a').innerText = file.original_name;
            fileRow.dataset.filename = file.name;
            fileCells[0].querySelector('a').href = `/f/${file.name}`;
            fileCells[1].innerText = formatBytes(file.size);
            if (file.expires) {
                timer.dataset.time = file.expires;
                fileCells[2].appendChild(timer);
            }
        });
    } else {
        fetch('/api/list', {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            },
        })
        .then((response) => response.json())
        .then((data) => localStorage.setItem('files', JSON.stringify(data.files)));
    }

    document.getElementById('corner-img').addEventListener('contextmenu', function(event) {
        event.preventDefault();
    });

    // media query for mobile
    const mobile = window.matchMedia('(max-width: 768px)');

    function handleMobile(e) {
        const small_dict = {'D': 'Days', 'H': 'Hours', 'M': 'Minutes', 'S': 'Seconds'};
        if (e.matches) {
            document.getElementById('upload-button').innerText = 'select files';
            document.querySelectorAll('.timer small').forEach(small => small.innerText = small.innerText[0]);
            document.getElementById('timer-template').content.querySelectorAll('small').forEach(small => small.innerText = small.innerText[0]);

            document.querySelectorAll('.permanent-date').forEach(e => {
                var dateTime = e.innerText.split('\n')[1].split(' ');
                console.log(dateTime);
                e.innerHTML = "<small>Uploaded:</small> " + dateTime[0];
                e.dataset.time = dateTime[1];
            });
        } else {
            document.getElementById('upload-button').innerText = 'select or drop files';
            document.querySelectorAll('.timer small').forEach(small => small.innerText = small_dict[small.innerText] || small.innerText);
            document.getElementById('timer-template').content.querySelectorAll('small').forEach(small => small.innerText = small_dict[small.innerText] || small.innerText);

            document.querySelectorAll('.permanent-date').forEach(e => {
                if (!e.dataset.time) return;
                e.innerHTML += ' ' + e.dataset.time;
            });
        }
    }

    handleMobile(mobile);
    mobile.addEventListener('change', handleMobile);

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
    }

    // set timer to update timers on page
    setInterval(updateTimer, 1000);
});


// format bytes to human readable format
function formatBytes(bytes) {
    const units = ['B', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB'];
    let i;
    for (i = 0; bytes >= 1024 && i < units.length - 1; i++) {
        bytes /= 1024;
    }
    return `${bytes.toFixed(0)} ${units[i]}`;
}

function handleFiles(files) {
    var fileRow, fileRows = [], fileCells;
    // create table rows for each file
    for (let i = 0; i < files.length; i++) { // maybe change to forEach
        fileRow = document.getElementById('file-list').querySelector('tbody').insertRow(-1);

        fileCells = [fileRow.insertCell(0), fileRow.insertCell(1), fileRow.insertCell(2)];
        fileCells[0].appendChild(document.createElement('a'));
        fileCells[0].querySelector('a').innerText = files[i].name;
        // fileCells[0].querySelector('a').href = `/f/${files[i].name}`;

        fileCells[1].dataset.size = files[i].size;
        fileCells[1].innerText = formatBytes(files[i].size);

        const progress = document.createElement('progress');
        progress.value = 0; progress.max = 100;
        fileCells[2].appendChild(progress);

        fileRows[i] = fileRow;
    }

    // scroll to the last file row
    document.getElementById('table-wrapper').scrollTo({
        top: fileRow.offsetTop,
        left: 0,
        behavior: "smooth",
    });

    uploadFiles(files, fileRows);
}

// store file in localStorage
function storeFile(file) {
    const files = JSON.parse(localStorage.getItem('files')) || [];
    files.push(file);
    localStorage.setItem('files', JSON.stringify(files));
}

// remove file from localStorage
function removeFile(filename) {
    const files = JSON.parse(localStorage.getItem('files')) || [];
    const index = files.findIndex(file => file.name === filename);
    if (index !== -1) {
        files.splice(index, 1);
        localStorage.setItem('files', JSON.stringify(files));
    }
}

function uploadFiles(files, fileRows) {
    const expiration = document.getElementById('expiration').value;
    for (let i = 0; i < files.length; i++) {
        const timer = document.getElementById('timer-template').content.querySelector('.timer').cloneNode(true);
        const formData = new FormData();
        formData.append('file', files[i]);
        if (parseInt(expiration)) formData.append('expiration', expiration);

        const xhr = new XMLHttpRequest();

        fileRows[i].xhrObject = xhr;

        xhr.upload.onprogress = function(event) {
            fileRows[i].cells[2].firstChild.value = event.loaded / event.total * 100;
        };

        xhr.upload.onerror = function() {
            fileRows[i].cells[2].innerHTML = 'Failed to upload';
        };

        xhr.upload.onabort = function() {
            fileRows[i].cells[2].innerHTML = 'Upload cancelled';
        };

        xhr.upload.timeout = function() {
            fileRows[i].cells[2].innerHTML = 'Upload timed out';
        };

        xhr.open('POST', '/api/upload', true);
        xhr.send(formData);
        xhr.onload = function() {
            if (xhr.status === 200) {
                const data = JSON.parse(xhr.responseText);

                storeFile({ created: data.created, expires: data.expiration, name: data.filename,
                            original_name: data.original_name, password: data.password, size: data.size});

                fileRows[i].dataset.filename = data.filename;
                fileRows[i].cells[0].querySelector('a').innerText = data.original_name;
                fileRows[i].cells[0].querySelector('a').href = `/f/${data.filename}`;

                setTimeout(() => {
                    fileRows[i].cells[2].innerHTML = '';
                    if (data.expiration) {
                        timer.dataset.time = data.expiration;
                        fileRows[i].cells[2].appendChild(timer);
                    } else {
                        var date = new Date(data.created * 1000);
                        var datestr = ('0' + date.getUTCDate()).slice(-2) + '/' + ('0' + (date.getUTCMonth() + 1)).slice(-2) + '/' + date.getUTCFullYear();
                        var timestr = ('0' + date.getUTCHours()).slice(-2) + ':' + ('0' + date.getUTCMinutes()).slice(-2) + ':' + ('0' + date.getUTCSeconds()).slice(-2);
                        fileRows[i].cells[2].innerHTML = "<span class='permanent-date'><small>Uploaded:</small> " + datestr + " " + timestr + "</span>";
                    }
                }, 300);
            } else {
                if (xhr.status === 500) {
                    document.body.innerHTML = xhr.responseText;
                    return;
                }
                if (xhr.status === 413) {
                    fileRows[i].cells[2].innerHTML = "<span>File size too large</span>";
                    fileRows[i].cells[2].classList.add('error');
                    return;
                }
                const data = JSON.parse(xhr.responseText);
                fileRows[i].cells[2].innerHTML = "<span>" + data.message + "</span>";
                fileRows[i].cells[2].classList.add('error');
            }
        };
    }
}

function updateTimer() {
    const timers = document.querySelectorAll('.timer:not(.expired)');
    timers.forEach(timer => {
        if (!timer.dataset.time ) {
            timer.parentElement.innerHTML = '';
            return;
        }
        const currentTime = Math.floor(Date.now() / 1000);
        const timerTime = parseInt(timer.dataset.time);
        const time = timerTime - currentTime;
        if (time <= 0) {
            timer.innerHTML = 'Expired';
            removeFile(timer.parentElement.parentElement.dataset.filename);
            timer.classList.add('expired');
            return;
        }
        const seconds = Math.max(0, Math.floor(time % 60));
        const minutes = Math.max(0, Math.floor(time / 60 % 60));
        const hours = Math.max(0, Math.floor(time / 60 / 60 % 24));
        const days = Math.max(0, Math.floor(time / 60 / 60 / 24));
        timer.querySelector('.Days').innerText = days.toString().padStart(2, '0');
        timer.querySelector('.Hours').innerText = hours.toString().padStart(2, '0');
        timer.querySelector('.Minutes').innerText = minutes.toString().padStart(2, '0');
        timer.querySelector('.Seconds').innerText = seconds.toString().padStart(2, '0');
    });
}

// sort table by column
function sortTable(n, descending = false, dataformat = 'string') {
    const tbody = document.querySelector('#file-list tbody');
    const trs = [...tbody.querySelectorAll('tr')];
    var ret = descending ? 1 : -1;

    // giga cringe but it is what it is
    if (dataformat === 'bytes') {
        trs.sort((a, b) => {
            const tdA = a.children[n];
            const tdB = b.children[n];
            const aBytes = parseInt(tdA.dataset.size)
            const bBytes = parseInt(tdB.dataset.size)
            if (aBytes < bBytes) return ret;
            if (aBytes > bBytes) return -ret;
            return 0;
        });
    } else {
        trs.sort((a, b) => {
            const tdA = a.children[n];
            const tdB = b.children[n];
            const innerTextA = tdA.innerText.toLowerCase();
            const innerTextB = tdB.innerText.toLowerCase();
            if (innerTextA < innerTextB) return ret;
            if (innerTextA > innerTextB) return -ret;
            return 0;
        });
    }

    trs.forEach(tr => tbody.appendChild(tr));
}

