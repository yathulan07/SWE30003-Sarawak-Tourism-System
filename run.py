from app import create_app

app = create_app()

if __name__ == "__main__":
    import os
    from pathlib import Path
    print(f"Application root: {Path(app.root_path).parent}", flush=True)
    print(f"DATA_BACKEND={app.config['DATA_BACKEND']}; UI_PREVIEW={app.config['UI_PREVIEW']}", flush=True)
    if app.config["DATA_BACKEND"] != "mysql":
        print("Public sample preview only. Staff sign-in is unavailable in this mode.", flush=True)
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
