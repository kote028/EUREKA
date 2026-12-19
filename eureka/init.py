import secrets
from pathlib import Path

p = Path(".env")
with p.open("x") as f:
    p.chmod(0o600)
    for key in [
        "EDITOR_KEY",
        "READER_KEY",
        "GRAPH_PASSWORD",
        "DB_PASSWORD",
        "DASH_PASSWORD",
    ]:
        f.write(f"{key}={secrets.token_hex(24)}\n")
