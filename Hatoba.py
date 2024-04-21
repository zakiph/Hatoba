from flask import Flask
from config import load_config

app = Flask(__name__, instance_relative_config=True)
load_config(app)

from db import get_db, init_app
from commands import add_commands
import api, index
init_app(app)
add_commands(app)
app.register_blueprint(api.bp)
app.register_blueprint(index.bp)

from datetime import datetime, timezone
import time, os
from threading import Thread

def delete_expired_files(interval=app.config['DELETION_INTERVAL']):
    with app.app_context():
        print('Deletion thread started.')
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
                    print(f'File {file["name"]} not found.')
                db.execute('DELETE FROM files WHERE id = ?', (file['id'],))
                db.commit()

            time.sleep(interval)

thread = Thread(target=delete_expired_files)
thread.daemon = True
thread.start()