"""Cau hinh pytest: dua src vao duong dan nhap, cung cap bang mau tinh tay va cau hinh thu."""

import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "src"))

from instacart.cau_hinh import CauHinh  # noqa: E402

# (order_id, user_id, order_number, order_dow, order_hour_of_day, days_since_prior_order)
DON_HANG = [
    (1, 1, 1, 0, 9, float("nan")), (2, 2, 1, 0, 9, float("nan")),
    (3, 1, 2, 1, 10, 1.0), (4, 2, 2, 2, 10, 2.0),
    (5, 1, 3, 3, 18, 2.0), (6, 1, 4, 4, 18, 1.0),
    (7, 2, 3, 5, 18, 3.0), (8, 2, 4, 6, 18, 1.0),
]
# (order_id, department, reordered)
DONG_SAN_PHAM = [
    (1, "produce", 1), (1, "produce", 1), (1, "dairy eggs", 0),
    (2, "produce", 1), (2, "produce", 0),
    (3, "dairy eggs", 1), (3, "snacks", 1), (3, "snacks", 1),
    (4, "dairy eggs", 0), (4, "snacks", 1), (4, "snacks", 1),
    (5, "dairy eggs", 0), (5, "snacks", 0), (5, "snacks", 0),
    (6, "dairy eggs", 0), (7, "dairy eggs", 0), (8, "dairy eggs", 0),
]


@pytest.fixture
def bang_mau() -> pd.DataFrame:
    """Bang sach 17 dong, 8 don, 3 nhom hang; moi so lieu deu tinh tay duoc.

    Nhom 'produce': 4 dong, tat ca vao ngay 0 (he so bien thien = can 6), mua lai 3/4.
    Nhom 'dairy eggs': 7 dong, moi ngay 1 dong (he so bien thien = 0), mua lai 1/7.
    Nhom 'snacks': 6 dong, ngay 1, 2, 3 moi ngay 2 dong (he so bien thien = can(4/3)), mua lai 4/6.
    """
    don = pd.DataFrame(DON_HANG, columns=["order_id", "user_id", "order_number", "order_dow",
                                          "order_hour_of_day", "days_since_prior_order"])
    dong = pd.DataFrame(DONG_SAN_PHAM, columns=["order_id", "department", "reordered"])
    return dong.merge(don, on="order_id", how="left")


@pytest.fixture
def dat_cau_hinh(monkeypatch):
    """Tra ve ham dat_cau_hinh(so_luot_mua_toi_thieu, bieu_do): dung cau hinh thu va thay tu_tep."""
    def dat(so_luot_mua_toi_thieu: int = 2, bieu_do: dict | None = None) -> CauHinh:
        du_lieu = yaml.safe_load((GOC / "cau_hinh.yaml").read_text(encoding="utf-8"))
        du_lieu["phan_tich"]["so_luot_mua_toi_thieu"] = so_luot_mua_toi_thieu
        du_lieu["bieu_do"].update(bieu_do or {})
        cau_hinh = CauHinh(du_lieu, GOC)
        monkeypatch.setattr(CauHinh, "tu_tep", lambda duong_dan=None: cau_hinh)
        return cau_hinh
    return dat
