import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("数据目录", str(tmp_path))
    from fastapi.testclient import TestClient

    import app.db as dbmod
    from app import seed

    dbmod.数据目录 = Path(tmp_path)
    dbmod.库路径 = Path(tmp_path) / "桥纽.db"
    seed.初始化库()
    from app.main import app

    return TestClient(app)
