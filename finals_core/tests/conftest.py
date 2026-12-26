"""Shared fixtures (owner: integration). The statement's examples 1 and 2 (section 3.3) verbatim."""
from __future__ import annotations

from pathlib import Path

import pytest

from finals_core.schema import dataset_files, load_instance

EX1_INPUT = {"W": 1500, "order": {"S": 60, "M": 30}, "pieces": [
    {"id": "R1", "size": "S", "quantity": 1, "vertices": [[0, 0], [60, 0], [60, 80], [0, 80]]},
    {"id": "R1", "size": "M", "quantity": 1, "vertices": [[0, 0], [64, 0], [64, 84], [0, 84]]}]}
EX1_OUTPUT = {"markers": [{"marker_id": 1, "spreads": [30]}], "placements": [
    {"marker_id": 1, "set_id": 1, "size": "S", "piece_id": "R1", "vertices": [[0, 0], [60, 0], [60, 80], [0, 80]]},
    {"marker_id": 1, "set_id": 2, "size": "S", "piece_id": "R1", "vertices": [[120, 80], [60, 80], [60, 0], [120, 0]]},
    {"marker_id": 1, "set_id": 3, "size": "M", "piece_id": "R1", "vertices": [[120, 0], [184, 0], [184, 84], [120, 84]]}]}

EX2_INPUT = {"W": 1500, "order": {"S": 200, "M": 275, "L": 250, "XL": 200}, "pieces": [
    {"id": "R1", "size": "S", "quantity": 1, "vertices": [[0, 0], [60, 0], [60, 80], [0, 80]]},
    {"id": "R1", "size": "M", "quantity": 1, "vertices": [[0, 0], [64, 0], [64, 84], [0, 84]]},
    {"id": "R1", "size": "L", "quantity": 1, "vertices": [[0, 0], [68, 0], [68, 88], [0, 88]]},
    {"id": "R1", "size": "XL", "quantity": 1, "vertices": [[0, 0], [72, 0], [72, 92], [0, 92]]}]}


def _r(mid, sid, size, x0, y0, w, h):
    return {"marker_id": mid, "set_id": sid, "size": size, "piece_id": "R1",
            "vertices": [[x0, y0], [x0 + w, y0], [x0 + w, y0 + h], [x0, y0 + h]]}


EX2_OUTPUT = {
    "markers": [{"marker_id": 1, "spreads": [80]}, {"marker_id": 2, "spreads": [40]},
                {"marker_id": 3, "spreads": [50]}, {"marker_id": 4, "spreads": [25]}],
    "placements": [
        _r(1, 1, "S", 0, 0, 60, 80), _r(1, 2, "S", 0, 80, 60, 80), _r(1, 3, "M", 0, 160, 64, 84),
        _r(1, 4, "M", 0, 244, 64, 84), _r(1, 5, "L", 0, 328, 68, 88), _r(1, 6, "L", 0, 416, 68, 88),
        _r(1, 7, "XL", 0, 504, 72, 92), _r(1, 8, "XL", 0, 596, 72, 92),
        _r(2, 1, "S", 0, 0, 60, 80), _r(2, 2, "M", 0, 80, 64, 84), _r(2, 3, "L", 0, 164, 68, 88),
        _r(2, 4, "XL", 0, 252, 72, 92),
        _r(3, 1, "M", 0, 0, 64, 84), _r(3, 2, "L", 0, 84, 68, 88),
        _r(4, 1, "M", 0, 0, 64, 84)]}


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: long real-solver test (run with -m slow)")


@pytest.fixture
def ex1():
    return load_instance(EX1_INPUT, "ex1"), EX1_OUTPUT


@pytest.fixture
def ex2():
    return load_instance(EX2_INPUT, "ex2"), EX2_OUTPUT


@pytest.fixture(scope="session")
def datasets():
    """name -> Instance for every finals_data/*.json (11 files)."""
    return {p.stem: load_instance(p) for p in dataset_files()}


@pytest.fixture(scope="session")
def data_path():
    return Path(__file__).resolve().parents[2] / "finals_data"
