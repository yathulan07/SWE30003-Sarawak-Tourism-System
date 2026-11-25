"""Start the local website, then open its URL once the socket is listening."""
import argparse
import os
from pathlib import Path
import sys
from threading import Thread
import webbrowser


def open_browser(url):
    try:
        if webbrowser.open(url):
            return
    except webbrowser.Error:
        pass
    print(f"Open this address in your browser: {url}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--preview", action="store_true",
        help="explicitly use sample data for a visual preview, without MySQL",
    )
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")

    os.chdir(Path(__file__).resolve().parent)
    if args.preview:
        # Process-local opt-in: never rewrite the developer's .env settings.
        os.environ["DATA_BACKEND"] = "sample"
        os.environ["UI_PREVIEW"] = "true"
    else:
        # The normal launcher always starts the integrated MySQL application.
        # Stale shell preview variables must not silently disable staff login.
        os.environ["DATA_BACKEND"] = "mysql"
        os.environ["UI_PREVIEW"] = "false"

    try:
        from app import create_app
        from werkzeug.serving import make_server
        app = create_app()
    except ModuleNotFoundError as exc:
        print(f"Missing Python dependency: {exc.name}")
        print("Install the project dependencies in PowerShell:")
        print(f'& "{sys.executable}" -m pip install -r requirements.txt')
        return 1
    except ValueError as exc:
        print(f"Startup configuration error: {exc}")
        print("Copy .env.example to .env if .env does not exist.")
        print("Set FLASK_SECRET_KEY and your MySQL settings in .env.")
        print("See docs/integration/DATABASE_AUTH_SETUP.md.")
        print("For a sample-data preview only: .\\start.bat --preview")
        return 1

    # Bind first. A configuration error or occupied port must not open a tab.
    # Keep one foreground server so closing the console stops the website.
    with make_server("127.0.0.1", args.port, app, threaded=True) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        if app.config["DATA_BACKEND"] == "sample":
            print("PUBLIC SAMPLE PREVIEW ONLY: staff sign-in is disabled.", flush=True)
        else:
            print("MySQL mode: using your configured database settings.", flush=True)
        print(f"Website listening at {url}", flush=True)
        print("Keep this window open. Press Ctrl+C to stop.", flush=True)
        if not args.no_browser:
            Thread(target=open_browser, args=(url,), daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nWebsite stopped.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
