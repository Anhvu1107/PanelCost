from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

Dimension = Annotated[int, Field(strict=True, gt=0, le=10**9)]
Amount = Annotated[
    Decimal, Field(ge=0, allow_inf_nan=False, max_digits=20, decimal_places=6)
]


class Estimate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    panels: Dimension
    length_mm: Dimension
    width_mm: Dimension
    waste_pct: Amount
    sheet_price_vnd_m2: Amount
    core_price_vnd_m2: Amount
    glue_vnd: Amount
    labor_vnd: Amount
    sale_vnd: Amount = Field(gt=0)
    target_pct: Amount = Field(lt=100)


class Calculation(BaseModel):
    area_m2: str
    sheet_m2: str
    sheet_cost_vnd: str
    core_cost_vnd: str
    glue_vnd: str
    labor_vnd: str
    direct_cost_vnd: str
    contribution_vnd: str
    margin_pct: str
    requires_review: bool
    min_sale_vnd: str
