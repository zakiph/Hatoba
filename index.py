from flask import (
    Blueprint, flash, g, session, redirect, render_template, request, url_for, current_app, send_from_directory
)
from werkzeug.exceptions import abort

from db import get_db

bp = Blueprint('index', __name__)

def format_bytes(size):
    units = ['B', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB']
    i = 0
    for i in range(9):
        if size < 1024.00 ** i:
            break
    return f'{size / 1024.00 ** (i - 1):.0f} {units[i - 1]}'

def format_expiration_option(option):
    unit_dict = {'m': 'Minutes', 'h': 'Hours', 'd': 'Days', 'w': 'Weeks'}
    expiration = {'value': int(option[:-1]), 'unit': option[-1]} if option != '0' else {'value': int(option), 'unit': ''} # very sloppy

    expiration['unit'] = unit_dict.get(expiration['unit'], "Never")
    if expiration['value'] == 1:
        expiration['unit'] = expiration['unit'][:-1]

    return f'{expiration["value"]} {expiration["unit"]}' if expiration["value"] else expiration["unit"]

bp.add_app_template_filter(format_bytes)
bp.add_app_template_filter(format_expiration_option)

@bp.route('/')
def index():
    if session.get('user_id'):
        db = get_db()
        files = db.execute(
            'SELECT f.name, f.original_name, f.size, strftime(\'%d/%m/%Y %H:%M:%S\', f.created) AS created, strftime(\'%s\', f.expires) AS expires, f.password'
            ' FROM files f JOIN users u ON f.owner = u.id'
            ' WHERE u.id = ?', (session['user_id'],)
        ).fetchall()
        return render_template('index.html', files=files, logged_in=True)
    elif not current_app.config.get('ALLOW_ANONYMOUS_UPLOAD'):
        return redirect(url_for('index.login'))
    return render_template('index.html')

@bp.route('/login')
def login():
    return render_template('login.html')

@bp.route('/f/<filename>')
def file(filename):
    db = get_db()
    file = db.execute(
        'SELECT * FROM files WHERE name = ?', (filename,)
    ).fetchone()
    if file is None:
        return abort(404)
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename, as_attachment=False, download_name=file['original_name'])

@bp.app_errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404