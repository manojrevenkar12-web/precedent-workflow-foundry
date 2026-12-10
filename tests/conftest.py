from pathlib import Path

import pytest
import yaml

from pwf import adapter as A
from pwf.sim.run import km_labels
from pwf.workflows.core import Workspace
from pwf.world.firm import build

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def world():
    return yaml.safe_load((ROOT / "configs/world.yml").read_text())


@pytest.fixture(scope="session")
def platform():
    return yaml.safe_load((ROOT / "configs/platform.yml").read_text())


def arche(world, style):
    return next(a for a in world["firms"] if a["style"] == style)


@pytest.fixture(scope="session")
def zurich(world):
    return build(world, arche(world, "zurich"), 7, 0)


@pytest.fixture(scope="session")
def geneva(world):
    return build(world, arche(world, "geneva"), 7, 1)


@pytest.fixture(scope="session")
def zws(zurich):
    return Workspace.build(zurich)


@pytest.fixture(scope="session")
def zad(world, platform, zurich):
    c, m = km_labels(zurich, platform["km_labels"]["clauses"], platform["km_labels"]["matters"])
    return A.learned(world, zurich, c, m)
