import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture(scope="session")
def bundle():
    from predict import load_bundle
    return load_bundle()


@pytest.fixture
def prius():
    return {"brand": "Toyota", "model": "Prius 41", "year": 2014, "import_year": 2020, "mileage": 150_000}
