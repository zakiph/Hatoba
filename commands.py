import click
from db import get_db
from werkzeug.security import generate_password_hash

@click.command('add-user')
@click.argument('username')
@click.argument('password')
def add_user_command(username, password):
    """Add a user."""
    db = get_db()
    if db.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone() is not None:
        click.echo(f'User {username} already exists.')
        return
    db.execute(
        'INSERT INTO users (username, password) VALUES (?, ?)',
        (username, generate_password_hash(password))
    )
    db.commit()
    click.echo(f'User {username} created.')

@click.command('delete-user')
@click.argument('username')
def delete_user_command(username):
    """Delete a user."""
    db = get_db()
    if db.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone() is None:
        click.echo(f'User {username} not found.')
    else:
        db.execute(
            'DELETE FROM users WHERE username = ?',
            (username,)
        )
        db.commit()
        click.echo(f'User {username} deleted.')


import configparser
from flask import current_app
from datetime import timedelta

config = configparser.ConfigParser()

config.read('config.ini')

@click.command('refresh-config')
def refresh_config_command():
    """Refresh the config."""
    with current_app.app_context():
        current_app.config['TITLE'] = config['app_settings'].get('title', '⌈HATOBA⌋')
        current_app.config['DATABASE'] = os.path.join(config['app_settings'].get('database_path', current_app.instance_path), 'hatoba.sqlite')
        current_app.config['UPLOAD_FOLDER'] = config['app_settings'].get('upload_folder', os.path.join(current_app.instance_path, 'files'))

        current_app.config['IS_BLACKLIST'] = config['app_settings'].getboolean('is_blacklist', False)
        file_extensions = set(config['app_settings'].get('file_extensions', '').lower().split(', '))
        if file_extensions != {''}:
            current_app.config['FILE_EXTENSIONS'] = file_extensions

        max_file_size = config['app_settings'].get('max_file_size')
        if max_file_size:
            current_app.config['MAX_CONTENT_LENGTH'] = (int(max_file_size) * 1024 * 1024)

        current_app.config['KEEP_ORIGINAL_NAME'] = config['app_settings'].getboolean('keep_original_name', False)

        fixed_expiration = config['app_settings'].get('fixed_expiration')
        if fixed_expiration:
            current_app.config['FIXED_EXPIRATION'] = fixed_expiration

        current_app.config['EXPIRATION_OPTIONS'] = config['app_settings'].get('expiration_options', '7d, 14d, 30d, 0').split(', ')

        current_app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=config['app_settings'].getint('session_lifetime', 31))
        current_app.config['DELETION_INTERVAL'] = config['app_settings'].getint('deletion_interval', 60)

        current_app.config['DISABLE_LOGIN'] = config['app_settings'].getboolean('disable_login', False)
        current_app.config['DISABLE_REGISTRATION'] = config['app_settings'].getboolean('disable_registration', False)
        current_app.config['ALLOW_ANONYMOUS_UPLOAD'] = config['app_settings'].getboolean('allow_anonymous_upload', True)

    click.echo('Config refreshed.')

from api import generate_random_string
import os

@click.command('add-file')
@click.argument('path')
def add_file_command(path):
    """Symlink local files to the database."""
    basename = os.path.basename(path)
    while True:
        filename = generate_random_string(8) + '.' + basename.rsplit('.', 1)[1].lower()
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(file_path):
            break
    # os.symlink(path, file_path)

    db = get_db()
    db.execute(
        'INSERT INTO files (name, original_name, size, type, password) VALUES (?, ?, ?, ?, ?)',
        (filename, basename, os.path.getsize(path), basename.rsplit('.', 1)[1].lower(), generate_random_string(16))
    )
    db.commit()

    click.echo(f'File {basename} added as {filename}.')
    click.echo(f'File link is /f/{filename}.')

from datetime import datetime

@click.command('print-stats')
def print_stats_command():
    """Print the stats."""
    db = get_db()
    users = db.execute('SELECT * FROM users').fetchall()
    click.echo(f'Number of users: {len(users)}')
    click.echo(f'New users in the past month: {len([user for user in users if user["created"] > datetime.now() - timedelta(days=30)])}')

    files = db.execute('SELECT * FROM files').fetchall()
    click.echo(f'Number of files: {len(files)}')
    click.echo(f'New files in the past month: {len([file for file in files if file["created"] > datetime.now() - timedelta(days=30)])}')
    click.echo(f'Total size: {sum(file["size"] for file in files)} bytes')
    click.echo(f'File types: {set(file["type"] for file in files)}')
    count_per_type = db.execute('SELECT type, COUNT(*) FROM files GROUP BY type').fetchall()
    click.echo('Files per type:')
    for type, count in count_per_type:
        click.echo(f'\t{type}: {count}')

def add_commands(app):
    app.cli.add_command(add_user_command)
    app.cli.add_command(delete_user_command)
    app.cli.add_command(refresh_config_command)
    app.cli.add_command(add_file_command)
    app.cli.add_command(print_stats_command)
