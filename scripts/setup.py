import os
import secrets

from app.config import ROOT


def main():
    path = ROOT / ".env"
    template = (ROOT / ".env.example").read_text(encoding="utf-8")
    config = template.replace("JWT_SECRET=\n", f"JWT_SECRET={secrets.token_urlsafe(48)}\n", 1)
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        print(".env already exists.")
    else:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(config)
        print("Created .env with a generated JWT secret.")


if __name__ == "__main__":
    main()
