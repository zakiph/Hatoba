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


from config import load_config
from flask import current_app
from api import generate_random_string
import os

@click.command('refresh-config')
def refresh_config_command():
    """Refresh the config."""
    with current_app.app_context():
        load_config(current_app)

    click.echo('Config refreshed.')

@click.command('add-file')
@click.argument('path')
def add_file_command(path):
    """Symlink local files to the database."""
    basename = os.path.basename(path)
    while True:
        filename = generate_random_string(8) + '.' + basename.rsplit('.', 1)[1].lower()
        server_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(server_path):
            break

    try:
        os.symlink(path, server_path)
    except OSError as e:
        click.echo(f'Failed to symlink {path}: {e}')
        return

    db = get_db()
    db.execute(
        'INSERT INTO files (name, original_name, size, type, password) VALUES (?, ?, ?, ?, ?)',
        (filename, basename, os.path.getsize(path), basename.rsplit('.', 1)[1].lower(), generate_random_string(16))
    )
    db.commit()

    click.echo(f'File {basename} added as {filename}.')
    click.echo(f'File link is http://{current_app.config["DOMAIN"]}/f/{filename}')

from datetime import datetime, timedelta

@click.command('print-stats')
def print_stats_command():
    """Print site stats."""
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
