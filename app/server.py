"""Application entrypoint inside app/ package for PS-17 folder organization."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import app

if __name__ == "__main__":
    try:
        from waitress import serve
        print("Serving JanaSeva on http://127.0.0.1:5000 (Waitress WSGI)")
        serve(app, host="127.0.0.1", port=5000)
    except ImportError:
        import logging
        import flask.cli
        flask.cli.show_server_banner = lambda *args, **kwargs: None
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
        print("Serving JanaSeva on http://127.0.0.1:5000")
        app.run(host="127.0.0.1", port=5000, debug=False)
