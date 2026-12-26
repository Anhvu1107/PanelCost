import json
from decimal import Decimal
from pathlib import Path

import pytest

from backend.pricing import calculate
from backend.schemas import Estimate

cases = json.loads((Path("fixtures") / "PC-001.json").read_text(encoding="utf8"))[
    "cases"
]
sample = cases[0]["request"]


@pytest.mark.parametrize("case", cases, ids=[c["name"] for c in cases])
def test_preview(client, case):
    response = client.post("/api/v1/quotes/preview", json=case["request"])
    assert response.status_code == case.get("expected_status", 200)
    for field, value in case.get("expected", {}).items():
        assert response.json()[field] == value


@pytest.mark.parametrize(
    "field,value",
    [
        ("panels", True),
        ("width_mm", 1.1),
        ("sale_vnd", "NaN"),
        ("target_pct", "Infinity"),
        ("labor_vnd", -1),
    ],
)
def test_invalid(client, field, value):
    r = client.post("/api/v1/quotes/preview", json={**sample, field: value})
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"][-1] == field


def test_fractional_area():
    result = calculate(
        Estimate(**{**sample, "panels": 3, "width_mm": 997, "length_mm": 2013})
    )
    assert result.sheet_cost_vnd == "1011508"
    assert result.core_cost_vnd == "391357"


def test_loss():
    result = calculate(Estimate(**{**sample, "sale_vnd": "10000000"}))
    assert result.requires_review and Decimal(result.margin_pct) == -155


def test_round_each_component():
    result = calculate(Estimate(**{**sample, "labor_vnd": "1.5", "glue_vnd": "0.5"}))
    assert result.direct_cost_vnd == "23300003"
