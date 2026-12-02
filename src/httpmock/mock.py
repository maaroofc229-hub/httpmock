import subprocess
from pathlib import Path
from typing import Any, Dict
import yaml

def load_mock_config(config_path: Path) -> Dict[str, Any]:
    if not config_path.exists():
        return {}
    with open(config_path, "r") as f:
        return yaml.safe_load(f) or {}

def serve_caddy(config: Dict[str, Any], port: int, directory: Path, use_docker: bool = False):
    if use_docker:
        # Generate a Caddyfile
        caddyfile_path = directory / "Caddyfile"
        with open(caddyfile_path, "w") as f:
            f.write(f":{port} {{\n")
            f.write(f"    root * /usr/share/caddy\n")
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
    else:
        print(f"Starting local Caddy server on port {port} serving {directory}...")
        cmd = [
            "caddy", "file-server", "--listen", f":{port}", "--root", str(directory.absolute())
        ]
        try:
            subprocess.run(cmd)
        except FileNotFoundError:
            print("Caddy binary not found locally. Please install it or use --docker.")

def serve_python(config: Dict[str, Any], port: int, directory: Path, use_docker: bool = False):
    if use_docker:
        print(f"Starting Python HTTP container on port {port} serving {directory}...")
        cmd = [
            "docker", "run", "--rm", "-p", f"{port}:{port}",
            "-v", f"{directory.absolute()}:/app", "-w", "/app",
            "python:3-alpine", "python", "-m", "http.server", str(port)
        ]
        subprocess.run(cmd)
    else:
        from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

        class Handler(SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=str(directory), **kwargs)

        print(f"Starting local Python HTTP server on port {port} serving {directory}...")
        server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Stopped.")

def serve_wiremock(config: Dict[str, Any], port: int, directory: Path, use_docker: bool = False):
    if use_docker:
        print(f"Starting WireMock container on port {port} serving {directory}...")
        cmd = [
            "docker", "run", "--rm", "-p", f"{port}:8080",
            "-v", f"{directory.absolute()}:/home/wiremock",
            "wiremock/wiremock:latest"
        ]
        subprocess.run(cmd)
    else:
        print(f"Starting local WireMock server on port {port} serving {directory}...")
        cmd = [
            "java", "-jar", "wiremock-standalone.jar", "--port", str(port), "--root-dir", str(directory.absolute())
        ]
        try:
            subprocess.run(cmd)
        except FileNotFoundError:
            print("Java or wiremock-standalone.jar not found locally. Please install them or use --docker.")

def serve(engine: str, config_path: Path, port: int, directory: Path, use_docker: bool = False):
    config = load_mock_config(config_path)
    if engine == "caddy":
        serve_caddy(config, port, directory, use_docker)
    elif engine == "python":
        serve_python(config, port, directory, use_docker)
    elif engine == "wiremock":
        serve_wiremock(config, port, directory, use_docker)
    else:
        print(f"Engine {engine} not fully implemented yet.")
