"""Run the API on localhost only."""

import os

from app import create_app

app = create_app()


if __name__ == "__main__":
    try:
        port = int(os.environ.get("PORT", "5000"))
    except ValueError:
        raise SystemExit("PORT must be a number.")
    if not 1024 <= port <= 65535:
        raise SystemExit("PORT must be between 1024 and 65535 so the app can bind without administrator rights.")
    debug = os.environ.get("FLASK_DEBUG", "0").strip() == "1"
    print(f"Lumen API listening at http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=debug, use_reloader=debug, threaded=True)
