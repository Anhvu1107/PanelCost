from decimal import ROUND_CEILING, ROUND_HALF_UP, localcontext
from decimal import Decimal as D

from .schemas import Calculation, Estimate


def money(value: D) -> D:
    return value.quantize(D(1), rounding=ROUND_HALF_UP)


def fixed(value: D) -> str:
    return format(value.quantize(D(".01"), rounding=ROUND_HALF_UP), "f")


def overview(cost: D, sale: D, target: D) -> dict:
    with localcontext() as ctx:
        ctx.prec = 90
        left = sale - cost
        minimum = (cost / ((100 - target) * 10)).to_integral_value(
            rounding=ROUND_CEILING
        ) * 1000
        return {
            "direct_cost_vnd": format(cost, "f"),
            "contribution_vnd": format(left, "f"),
            "margin_pct": fixed(left * 100 / sale),
            "requires_review": left * 100 < target * sale,
            "min_sale_vnd": format(minimum, "f"),
        }


def sizes(data: Estimate):
    with localcontext() as ctx:
        ctx.prec = 90
        area = D(data.panels * data.length_mm * data.width_mm) / 1_000_000
        return area, area * 2 * (1 + data.waste_pct / 100)


def calculate(data: Estimate) -> Calculation:
    with localcontext() as ctx:
        ctx.prec = 90
        area, sheet = sizes(data)
        steel = money(sheet * data.sheet_price_vnd_m2)
        core = money(area * data.core_price_vnd_m2)
        glue, labor = money(data.glue_vnd), money(data.labor_vnd)
        return Calculation(
            area_m2=fixed(area),
            sheet_m2=fixed(sheet),
            sheet_cost_vnd=str(steel),
            core_cost_vnd=str(core),
            glue_vnd=str(glue),
            labor_vnd=str(labor),
            **overview(steel + core + glue + labor, data.sale_vnd, data.target_pct),
        )
