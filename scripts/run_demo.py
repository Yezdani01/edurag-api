import os

import uvicorn

from app.config import ROOT
from scripts import setup


if __name__ == "__main__":
    setup.main()
    os.environ["EDURAG_MODE"] = "demo"
    os.environ["DATABASE_URL"] = f"sqlite:///{ROOT / 'demo.db'}"
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000)
