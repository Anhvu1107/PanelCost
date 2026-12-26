"""Business grants. Only the admin role itself confers account administration."""

from typing import Literal

Role = Literal["sales", "manager", "warehouse", "admin"]
LABELS = {
    "quotes.read": "Xem báo giá và lịch sử",
    "quotes.write": "Tính, tạo và sửa báo giá",
    "quotes.send": "Đánh dấu đã gửi",
    "quotes.approve": "Duyệt giữ giá",
    "prices.preview": "Xem và kiểm tra bảng giá",
    "prices.confirm": "Áp dụng bảng giá",
    "stock.read": "Xem tồn kho và nhật ký",
    "stock.receipt": "Nhập kho",
    "stock.issue": "Xuất kho",
    "stock.return": "Trả kho",
    "reconciliation.read": "Xem đối chiếu chi phí",
    "reconciliation.confirm": "Xác nhận đối chiếu",
}
REQUIRES = {
    "quotes.write": "quotes.read",
    "quotes.send": "quotes.read",
    "quotes.approve": "quotes.read",
    "prices.confirm": "prices.preview",
    "stock.receipt": "stock.read",
    "stock.issue": "stock.read",
    "stock.return": "stock.read",
    "reconciliation.read": "quotes.read",
    "reconciliation.confirm": "reconciliation.read",
}
SALES = [
    "quotes.read",
    "quotes.write",
    "quotes.send",
    "prices.preview",
    "stock.read",
    "reconciliation.read",
]
PRESETS = {
    "sales": SALES,
    "manager": [*SALES, "quotes.approve", "prices.confirm", "reconciliation.confirm"],
    "warehouse": ["stock.read", "stock.receipt", "stock.issue", "stock.return"],
    "admin": list(LABELS),
}


def grants(user) -> list[str]:
    return PRESETS[user.role] if user.permissions is None else user.permissions


def identity(user):
    return {
        "username": user.username,
        "name": user.name,
        "role": user.role,
        "permissions": grants(user),
    }
