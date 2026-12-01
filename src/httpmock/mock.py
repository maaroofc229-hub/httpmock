import subprocess
from pathlib import Path
from typing import Any, Dict

import yaml


def load_mock_config(config_path: Path) -> Dict[str, Any]:
    if not config_path.exists():
        return {}
    with open(config_path, "r") as f:
        return yaml.safe_load(f) or {}

def serve_caddy(config: Dict[str, Any], port: int, directory: Path):
    # Generate a Caddyfile
    caddyfile_path = directory / "Caddyfile"
    with open(caddyfile_path, "w") as f:
        f.write(f":{port} {{\n")
        f.write(f"    root * {directory.absolute()}\n")
        f.write("    file_server\n")
        f.write("}\n")

    print(f"Starting Caddy container on port {port} serving {directory}...")
    cmd = [
        "docker", "run", "--rm", "-p", f"{port}:{port}",
        "-v", f"{directory.absolute()}:/usr/share/caddy",
        "-v", f"{caddyfile_path.absolute()}:/etc/caddy/Caddyfile",
        "caddy:alpine"
    ]
    subprocess.run(cmd)

def serve_python(config: Dict[str, Any], port: int, directory: Path):
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(directory), **kwargs)

    print(f"Starting Python HTTP server on port {port} serving {directory}...")
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")

def serve_wiremock(config: Dict[str, Any], port: int, directory: Path):
    print(f"Starting WireMock container on port {port} serving {directory}...")
    cmd = [
        "docker", "run", "--rm", "-p", f"{port}:8080",
        "-v", f"{directory.absolute()}:/home/wiremock",
        "wiremock/wiremock:latest"
    ]
    subprocess.run(cmd)

def serve(engine: str, config_path: Path, port: int, directory: Path):
    config = load_mock_config(config_path)
    if engine == "caddy":
        serve_caddy(config, port, directory)
    elif engine == "python":
        serve_python(config, port, directory)
    elif engine == "wiremock":
        serve_wiremock(config, port, directory)
    else:
        print(f"Engine {engine} not fully implemented yet.")
