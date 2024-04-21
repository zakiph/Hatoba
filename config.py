import configparser, os, sys, errno, secrets
from datetime import timedelta

def generate_store_secret_key():
    key_file = 'secret_key'
    if not os.path.exists(key_file):
        key = secrets.token_hex()
        with open(key_file, 'w') as f:
            f.write(key)
        return key
    with open(key_file, 'r') as f:
        return f.read()

def load_config(app, config_path='config.ini'):
    config = configparser.ConfigParser()
    config.read(config_path)

    app.config.from_mapping(
        SECRET_KEY=generate_store_secret_key() if not app.debug else 'dev',
        TITLE=config['app_settings'].get('title', 'HATOBA'),
        DESCRIPTION=config['app_settings'].get('description', 'A simple file hosting service.'),
        DOMAIN=config['app_settings'].get('domain', 'localhost:5000'),
        DATABASE=os.path.join(config['app_settings'].get('database_path', app.instance_path), 'hatoba.sqlite'),
        UPLOAD_FOLDER=config['app_settings'].get('upload_folder', os.path.join(app.instance_path, 'files')),
        FILE_EXTENSIONS=set(config['app_settings'].get('file_extensions', '').lower().split(', ')) if config['app_settings'].get('file_extensions') else None,
        IS_BLACKLIST=config['app_settings'].getboolean('is_blacklist', False),
        MAX_CONTENT_LENGTH=(int(config['app_settings'].get('max_file_size')) * 1024 * 1024) if config['app_settings'].get('max_file_size') else None,
        KEEP_ORIGINAL_NAME=config['app_settings'].getboolean('keep_original_name', False),
        FIXED_EXPIRATION=config['app_settings'].get('fixed_expiration'),
        EXPIRATION_OPTIONS=config['app_settings'].get('expiration_options', '30m, 6h, 1d, 2w').split(', '),
        PERMANENT_SESSION_LIFETIME=timedelta(days=config['app_settings'].getint('session_lifetime', 31)),
        DELETION_INTERVAL=config['app_settings'].getint('deletion_interval', 60),
        DISABLE_LOGIN=config['app_settings'].getboolean('disable_login', False),
        DISABLE_REGISTRATION=config['app_settings'].getboolean('disable_registration', False),
        ALLOW_ANONYMOUS_UPLOAD=config['app_settings'].getboolean('allow_anonymous_upload', True)
    )

    try:
        os.makedirs(app.instance_path, exist_ok=True)
        os.makedirs(os.path.dirname(app.config['DATABASE']), exist_ok=True)
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    except OSError as e:
        print(e)
        sys.exit(errno.EACCES)

def print_config(app):
    for key in app.config:
        print(f'{key}: {app.config[key]}')