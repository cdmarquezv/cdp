import os
import tempfile
from pathlib import Path

# Base temporal y pequeña, sin Gemini. Tiene que fijarse antes de importar la app.
_tmp = Path(tempfile.mkdtemp(prefix="cdp_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["MODEL_DIR"] = str(_tmp / "modelos")
os.environ["CLIENTES_DEMO"] = "1500"
os.environ["AUTO_SEED"] = "true"
os.environ["GEMINI_API_KEY"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from app.main import app

    with TestClient(app) as c:
        yield c
