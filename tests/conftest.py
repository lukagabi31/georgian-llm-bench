from pathlib import Path

import pytest

from kabench.dataset import load

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "bench"


@pytest.fixture(scope="session")
def items():
    return load(BENCH)


@pytest.fixture(scope="session")
def by_id(items):
    return {it.id: it for it in items}
