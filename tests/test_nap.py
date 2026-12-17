
"""Kiem thu nap_du_lieu Instacart."""

from pathlib import Path
import shutil

import pandas as pd
import pytest

from src.instacart import nap_du_lieu
from src.instacart.nap import ThieuTepError, ThieuCotError


# Duong dan den thu muc du lieu mau
THU_MUC_MAU = (
    Path(__file__).resolve().parents[1]
    / "tests"
    / "du_lieu_mau"
)


def test_nap_du_lieu_hop_nhat_cac_nguon():
    """Kiem tra nap va ket hop 5 bang du lieu."""

    bang = nap_du_lieu(THU_MUC_MAU)

    assert isinstance(bang, pd.DataFrame)
    assert len(bang) > 0

    cac_cot = [
        "order_id",
        "user_id",
        "product_id",
        "product_name",
        "aisle",
        "department",
    ]

    for cot in cac_cot:
        assert cot in bang.columns


def test_nap_du_lieu_chi_su_dung_prior():
    """Kiem tra du lieu duoc nap tu tep prior."""

    bang = nap_du_lieu(THU_MUC_MAU)

    assert len(bang) > 0
    assert "order_id" in bang.columns
    assert "product_id" in bang.columns


def test_nap_du_lieu_giu_dong_khong_khop():
    """Kiem tra dong co product_id khong ton tai trong products."""

    bang = nap_du_lieu(THU_MUC_MAU)

    dong = bang[bang["product_id"] == 9998]

    assert len(dong) > 0
    assert dong["product_name"].isna().all()


def test_nap_du_lieu_thieu_tep(tmp_path):
    """Kiem tra loi khi thieu tep nguon."""

    with pytest.raises(ThieuTepError):
        nap_du_lieu(tmp_path)


def test_nap_du_lieu_thieu_cot_khoa(tmp_path):
    """Kiem tra loi khi bang nguon thieu cot khoa."""

    # Sao chep 5 tep mau vao thu muc tam
    for tep in THU_MUC_MAU.glob("*.csv"):
        shutil.copy2(tep, tmp_path / tep.name)

    # Xoa cot order_id trong bang order_products
    tep = tmp_path / "order_products__prior.csv"

    bang_prior = pd.read_csv(tep)
    bang_prior.drop(columns=["order_id"], inplace=True)
    bang_prior.to_csv(tep, index=False)

    with pytest.raises(ThieuCotError):
        nap_du_lieu(tmp_path)
