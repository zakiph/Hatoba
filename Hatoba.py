import os, errno
from flask import Flask, has_app_context
from datetime import timedelta

import configparser

config = configparser.ConfigParser()

config.read('config.ini')

app = Flask(__name__, instance_relative_config=True)
app.config['SECRET_KEY'] = 'dev'

app.config['TITLE'] = config['app_settings'].get('title', '⌈HATOBA⌋')
app.config['DATABASE'] = os.path.join(config['app_settings'].get('database_path', app.instance_path), 'hatoba.sqlite')
app.config['UPLOAD_FOLDER'] = config['app_settings'].get('upload_folder', os.path.join(app.instance_path, 'files'))

app.config['IS_BLACKLIST'] = config['app_settings'].getboolean('is_blacklist', False)
file_extensions = set(config['app_settings'].get('file_extensions', '').lower().split(', '))
if file_extensions != {''}:
    app.config['FILE_EXTENSIONS'] = file_extensions

max_file_size = config['app_settings'].get('max_file_size')
if max_file_size:
    app.config['MAX_CONTENT_LENGTH'] = (int(max_file_size) * 1024 * 1024)

app.config['KEEP_ORIGINAL_NAME'] = config['app_settings'].getboolean('keep_original_name', False)

fixed_expiration = config['app_settings'].get('fixed_expiration')
if fixed_expiration:
    app.config['FIXED_EXPIRATION'] = fixed_expiration

app.config['EXPIRATION_OPTIONS'] = config['app_settings'].get('expiration_options', '7d, 14d, 30d, 0').split(', ')

app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=config['app_settings'].getint('session_lifetime', 31))
app.config['DELETION_INTERVAL'] = config['app_settings'].getint('deletion_interval', 60)

app.config['DISABLE_LOGIN'] = config['app_settings'].getboolean('disable_login', False)
app.config['DISABLE_REGISTRATION'] = config['app_settings'].getboolean('disable_registration', False)
app.config['ALLOW_ANONYMOUS_UPLOAD'] = config['app_settings'].getboolean('allow_anonymous_upload', True)

try:
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(os.path.dirname(app.config['DATABASE']), exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
except OSError as e:
    if e.errno == errno.EACCES:
        print('Permission denied.')
    if e.errno == errno.EROFS:
        print('Read-only filesystem.')
    if e.errno == errno.ENOSPC:
        print('No space left on device.')
    if e.errno == errno.ENOTDIR:
        print('Not a directory.')
    if e.errno == errno.EPERM:
        print('Operation not permitted.')


from db import get_db, init_app
from commands import add_commands
import api, index
init_app(app)
add_commands(app)
app.register_blueprint(api.bp)
app.register_blueprint(index.bp)


from datetime import datetime, timezone
import time
from threading import Thread

def delete_expired_files(interval=app.config['DELETION_INTERVAL']):
    with app.app_context():
        while True:
            db = get_db()
            now = datetime.now(timezone.utc)
            files = db.execute(
                'SELECT id, name FROM files WHERE expires <= ?',
                (now,)
            ).fetchall()

            for file in files:
                try:
                    os.remove(os.path.join(app.config['UPLOAD_FOLDER'], file['name']))
                except FileNotFoundError:
                    print(f'File {file["name"]} not found.') #temp fix for idk what something we'll see
                db.execute('DELETE FROM files WHERE id = ?', (file['id'],))
                db.commit()

            time.sleep(interval)
if has_app_context():
    thread = Thread(target=delete_expired_files)
    thread.daemon = True
    thread.start()