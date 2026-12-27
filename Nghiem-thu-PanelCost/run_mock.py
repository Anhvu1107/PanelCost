"""From PanelCost root, run with the project's Python and an isolated TEST_DATABASE_URL."""

import json
import sys
from contextlib import contextmanager
from datetime import datetime
from decimal import ROUND_HALF_UP
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from backend.tests import conftest as setup
from backend.tests.test_prices import confirm, upload

# Panels, length/width (mm), loss %, glue, labor, sale, issued, returned (m²),
# purchase price, assumed old/new minutes and simulated scenario.
cases = [
    (
        50,
        2000,
        1000,
        5,
        700000,
        1500000,
        30000000,
        225,
        5,
        88000,
        18,
        12,
        "Giá tôn tăng",
    ),
    (50, 2000, 1000, 5, 700000, 720000, 30000000, 212, 2, 88000, 22, 15, "Đúng 12%"),
    (50, 2000, 1000, 5, 700000, 720001, 30000000, 211, 1, 88000, 16, 12, "Thêm 1 đ"),
    (20, 1500, 1000, 5, 230000, 410000, 9800000, 69, 4, 83000, 21, 20, "Giá mua thấp"),
    (36, 2500, 1000, 0, 490000, 990000, 24800000, 186, 6, 90500, 25, 19, "Hao hụt 0%"),
    (
        12,
        3000,
        1200,
        4,
        410000,
        420000,
        14000000,
        96,
        8,
        86000,
        17,
        17,
        "Tấm rộng 1,2 m",
    ),
    (
        24,
        2400,
        1000,
        6,
        360000,
        840000,
        17000000,
        129,
        3,
        91500,
        24,
        19,
        "Vượt định mức",
    ),
    (18, 2000, 950, 3, 250000, 480000, 11500000, 74, 5, 80000, 15, 16, "Giá mua cũ"),
    (
        60,
        2000,
        1000,
        7,
        900000,
        1870000,
        36100000,
        269,
        11,
        89200,
        28,
        19,
        "Đơn 60 tấm",
    ),
    (16, 1250, 1100, 2, 180000, 270000, 7000000, 48, 4, 85700, 23, 15, "Dùng ít hơn"),
]


def rounded(x):
    return int(D(x).quantize(D(1), rounding=ROUND_HALF_UP))


def checked(r, status=200):
    assert r.status_code == status, (r.request.url, r.status_code, r.text[:500])
    return r.json()


def run():
    sales, mgr, wh = [setup.logged(name) for name in ("sales", "manager", "warehouse")]
    prices = checked(upload(mgr))
    assert checked(confirm(mgr, prices))["inserted"] == 2

    def slip(ref, kind, qty, code=None):
        return {
            "key": ref,
            "reference": ref,
            "kind": kind,
            "quantity": str(qty),
            "order": code,
            "lot": "T-012",
            "unit": "m2",
        }

    move = "/api/v1/stock/movements"
    checked(wh.post(move, json=slip("PN-AN", "RECEIPT", 2000)))
    rows = []
    for i, (
        n,
        L,
        W,
        w,
        glue,
        labor,
        sale,
        issued,
        returned,
        price,
        old,
        new,
        label,
    ) in enumerate(cases, 1):
        code = f"AN-{i:02d}"
        inputs = {
            "panels": n,
            "length_mm": L,
            "width_mm": W,
            "waste_pct": w,
            "sheet_price_vnd_m2": 80000,
            "core_price_vnd_m2": 65000,
            "glue_vnd": glue,
            "labor_vnd": labor,
            "sale_vnd": sale,
            "target_pct": 12,
        }
        # Independent of backend pricing routines. Decide before reading API results.
        area = D(n * L * W) / 1000000
        planned = area * 2 * (100 + w) / 100
        other = rounded(area * 65000) + glue + labor
        initial = rounded(planned * 80000) + other
        updated = rounded(planned * 88000) + other
        warn = 100 * updated > 88 * sale
        net = issued - returned
        independent = rounded(net * price) + other
        base = "/api/v1/quotes"
        url = base + "/" + code
        saved = checked(
            sales.post(
                base,
                json={
                    "code": code,
                    "project": "Mô phỏng " + code,
                    "inputs": inputs,
                    "locked_m2": 0,
                },
            ),
            201,
        )
        assert (
            saved.get("customer") in (None, "")
            and saved["project"] == "Mô phỏng " + code
        )
        checked(sales.post(url + "/send", json={"revision": saved["revision"]}))
        q = checked(mgr.get(url))
        imp = q["impact"]
        assert (
            imp["active"]
            and imp["review"] is warn
            and int(imp["direct_cost_vnd"]) == updated
        )
        decision = {
            "reason": "Duyệt đơn thử " + code,
            "revision": q["revision"],
            "price_id": imp["price_id"],
        }
        checks = []
        if i == 1:
            checked(wh.post(url + "/approve", json=decision), 403)
            checks.append("Thủ kho không được duyệt (403)")
        checked(mgr.post(url + "/approve", json=decision))
        px = slip("PX-" + code, "ISSUE", issued, code)
        pt = slip("PT-" + code, "RETURN", returned, code)
        checked(wh.post(move, json=px))
        if i == 1:
            checked(wh.post(move, json={**pt, "quantity": issued + 1}), 409)
            checks.append("Từ chối trả quá lượng xuất (409)")
        first = checked(wh.post(move, json=pt))
        if i == 1:
            assert checked(wh.post(move, json=pt)) == first
            checks.append("Gửi lại phiếu trả vẫn chỉ có một phiếu trả")
        path = f"/api/v1/orders/{code}/reconciliation"
        pre = checked(mgr.get(path))
        assert (
            pre["can_confirm"] and "actual" not in pre and len(pre["movement_ids"]) == 2
        )
        post = {
            "revision": pre["revision"],
            "reference": "HD-" + code,
            "actual_price": price,
            "movement_ids": pre["movement_ids"],
            "confirmed": True,
        }
        result = checked(mgr.post(path, json=post))
        actual = int(result["actual"])
        assert (
            D(result["used"]) == net
            and int(result["initial"]) == initial
            and actual == independent
        )
        assert int(result["price_part"]) + int(result["usage_part"]) == actual - initial

        def yes(v):
            return "Có" if v else "Không"

        row = {
            "code": code,
            "inputs": inputs,
            "issued": issued,
            "returned": returned,
            "net": net,
            "buy_price": price,
            "initial": initial,
            "updated": updated,
            "independent": independent,
            "actual": actual,
            "expected": yes(warn),
            "review": yes(imp["review"]),
            "oldMin": old,
            "newMin": new,
            "note": ("Cũ" if i % 2 else "App") + " • " + label,
            "checks": checks,
            "slips": [px, pt],
            "invoice": post,
            "api_impact": imp,
            "api_result": result,
        }
        assert result["status"] == "ready" and {
            m["reference"] for m in result["movements"]
        } == {px["reference"], pt["reference"]}
        assert result["reference"] == post["reference"]
        rows.append(row)
        print(code, independent, actual, yes(warn), yes(imp["review"]), checks)
    return rows


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    with (
        contextmanager(setup.isolated.__wrapped__)(),
        contextmanager(setup.db.__wrapped__)(),
    ):
        rows = run()
    assert len(rows) == 10 and len({r["expected"] for r in rows}) == 2
    output = {
        "scope": "Mô phỏng, thời gian và chứng từ giả lập. API và PostgreSQL chạy thật.",
        "run_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "rows": rows,
    }
    Path(__file__).with_name("mock.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("PASS", len(rows), "mock orders. Test schema removed.")
