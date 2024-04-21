import os, string, secrets
from datetime import datetime, timedelta, timezone

from flask import (
    Blueprint, request, session, current_app
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from db import get_db

try:
    from magika import Magika
    magika = Magika()
except ImportError:
    print('Magika is not installed. If you wish to use it, please install it with "pip install magika".')
    magika = None

bp = Blueprint('api', __name__, url_prefix='/api')

@bp.route('/register', methods=('POST',))
def register():
    if current_app.config.get('DISABLE_REGISTRATION'):
        return {'message': 'Registration is disabled.'}, 400

    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    files    = data.get('files')

    db = get_db()

    if not username:
        return {'message': 'Username is required.'}, 400
    elif not password:
        return {'message': 'Password is required.'}, 400
    elif len(username) < 4:
        return {'message': 'Username must be at least 4 characters.'}, 400
    elif len(username) > 20:
        return {'message': 'Username must be at most 20 characters.'}, 400
    elif len(password) < 8:
        return {'message': 'Password must be at least 8 characters.'}, 400
    elif db.execute(
        'SELECT id FROM users WHERE username = ?', (username,)
    ).fetchone() is not None:
        return {'message': f'User {username} is already registered.'}, 400

    db.execute(
        'INSERT INTO users (username, password) VALUES (?, ?)',
        (username, generate_password_hash(password))
    )
    db.commit()

    # set owner of files to the new user if no owner is set
    if files:
        user_id = db.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()['id']
        for file in files:
            db.execute(
                'UPDATE files SET owner = ? WHERE name = ? AND owner IS NULL',
                (user_id, file['name'])
            )
        db.commit()

    session.clear()
    session.permanent = True
    session['user_id'] = db.execute(
        'SELECT id FROM users WHERE username = ?', (username,)
    ).fetchone()['id']
    return {'message': f'User {username} created.'}


@bp.route('/login', methods=('POST',))
def login():
    if current_app.config.get('DISABLE_LOGIN'):
        return {'message': 'Login is disabled.'}, 400

    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    files    = data.get('files')

    if not username:
        return {'message': 'Username is required.'}, 400
    elif not password:
        return {'message': 'Password is required.'}, 400

    db = get_db()

    user = db.execute(
        'SELECT * FROM users WHERE username = ?', (username,)
    ).fetchone()

    if user is None:
        return {'message': 'User not found.'}, 400
    elif not check_password_hash(user['password'], password):
        return {'message': 'Incorrect password.'}, 400

    # set owner of files to the new user if no owner is set
    if files:
        for file in files:
            db.execute(
                'UPDATE files SET owner = ? WHERE name = ? AND owner IS NULL',
                (user['id'], file['name'])
            )
        db.commit()

    session.clear()
    session.permanent = True
    session['user_id'] = user['id']
    return {'message': 'Logged in.'}


@bp.route('/logout', methods=('POST',))
def logout():
    session.clear()
    return {'message': 'Logged out.'}

def allowed_file_default(file):
    filename = file.filename
    if not current_app.config.get('FILE_EXTENSIONS'):
        return '.' in filename
    if current_app.config['IS_BLACKLIST']:
        return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() not in current_app.config['FILE_EXTENSIONS']
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['FILE_EXTENSIONS']

def allowed_file_magika(file):
    filetype = magika.identify_bytes(file.stream.read()).output.ct_label
    file.stream.seek(0)
    if not current_app.config.get('FILE_EXTENSIONS'):
        return '.' in file.filename
    if current_app.config['IS_BLACKLIST']:
        return filetype not in current_app.config['FILE_EXTENSIONS']
    return filetype in current_app.config['FILE_EXTENSIONS']

def generate_random_string(length):
    alphabet = string.ascii_letters + string.digits
    random_string = ''.join(secrets.choice(alphabet) for i in range(length))
    return random_string


@bp.route('/upload', methods=('POST',))
def upload():
    if not session.get('user_id') and not current_app.config.get('ALLOW_ANONYMOUS_UPLOAD'):
        return {'message': 'Not logged in.'}, 400

    if 'file' not in request.files:
        return {'message': 'No file part.'}, 400

    file = request.files['file']
    if file.filename == '':
        return {'message': 'No selected file.'}, 400

    if magika is None:
        allowed_file = allowed_file_default
    else:
        allowed_file = allowed_file_magika

    if file and allowed_file(file):
        if current_app.config['KEEP_ORIGINAL_NAME']:
            filename = secure_filename(file.filename)
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            if os.path.exists(file_path):
                return {'message': 'Filename already exists.'}, 400 #TODO: maybe later add something to the filename
        else:
            while True:
                filename = generate_random_string(8) + '.' + file.filename.rsplit('.', 1)[1].lower()
                file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                if not os.path.exists(file_path):
                    break

        file.save(file_path)
        file.stream.seek(0)

        expiration_options = {
            'm': timedelta(minutes=1),
            'h': timedelta(hours=1),
            'd': timedelta(days=1),
            'w': timedelta(weeks=1)
        }

        expiration = (datetime.now(timezone.utc) + expiration_options[request.form.get('expiration')[-1]] * int(request.form.get('expiration')[:-1])) if request.form.get('expiration') else None
        if current_app.config.get('FIXED_EXPIRATION'):
            expiration = (datetime.now(timezone.utc) + expiration_options[current_app.config['FIXED_EXPIRATION'][-1]] * int(current_app.config['FIXED_EXPIRATION'][:-1]))

        filetype = magika.identify_bytes(file.stream.read()).output.ct_label if magika is not None else filename.rsplit('.', 1)[1].lower()
        password = generate_random_string(16)
        db = get_db()
        db.execute(
            'INSERT INTO files (owner, name, original_name, type, size, expires, password) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (session.get('user_id'), filename, secure_filename(file.filename), filetype, os.path.getsize(file_path), expiration, password,)
        )
        db.commit()

        return {'message': 'File uploaded.',
                'filename': filename,
                'original_name': secure_filename(file.filename),
                'password': password,
                'size': os.path.getsize(file_path),
                'expiration': int(expiration.timestamp()) if expiration else None}
    return {'message': 'File type not allowed.'}, 400


@bp.route('/delete', methods=('POST',))
def delete():
    data = request.get_json()
    filename = data.get('filename')
    password = data.get('password')

    db = get_db()
    file = db.execute(
        'SELECT * FROM files WHERE name = ?', (filename,)
    ).fetchone()

    if file is None:
        return {'message': 'File not found.'}, 400
    elif not (file['password'] == password):
        return {'message': 'Incorrect password.'}, 400
    elif file['owner'] != session.get('user_id'): #does file owner return None if there is no owner?
        return {'message': 'You do not own this file.'}, 400

    file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    os.remove(file_path)
    db.execute('DELETE FROM files WHERE name = ?', (filename,))
    db.commit()
    return {'message': 'File deleted.'}

@bp.route('/list', methods=('GET',))
def list_files():
    if not session.get('user_id'): # maybe allow sending login details in the request
        return {'message': 'Not logged in.'}, 400
    db = get_db()
    files = db.execute(
        'SELECT f.name, f.original_name, f.size, strftime(\'%s\', f.expires) AS expires, f.password'
        ' FROM files f JOIN users u ON f.owner = u.id'
        ' WHERE u.id = ?', (session.get('user_id'),)
    ).fetchall()
    return {'files': [dict(file) for file in files]}