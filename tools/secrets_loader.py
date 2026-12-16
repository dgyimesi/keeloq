from pathlib import Path

SECRETS_FILE = Path(__file__).resolve().parent.parent / "esphome" / "secrets.yaml"

def load_secrets(path=SECRETS_FILE):
    # Minimal flat `key: "value"` parser so PyYAML isn't required
    secrets = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        secrets[key.strip()] = value.strip().strip("\"'")
    return secrets

def parse_int(value):
    # Accepts C-style literals such as 0x1234ULL
    return int(value.rstrip("ULul"), 0)

def get_int(secrets, key):
    return parse_int(secrets[key])

def get_int_list(secrets, key):
    return [parse_int(v.strip()) for v in secrets[key].split(",") if v.strip()]
