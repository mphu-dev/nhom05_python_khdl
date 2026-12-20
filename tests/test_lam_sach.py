"""Kiem thu lam_sach va thong_ke_lam_sach Instacart."""

from pathlib import Path

import pandas as pd
import pytest

from instacart import lam_sach, thong_ke_lam_sach
from instacart.lam_sach import (
    ThieuCotError,
    DuLieuRongError,
    CotToanThieuError,
)


# Duong dan den thu muc du lieu mau
THU_MUC_MAU = (
    Path(__file__).resolve().parents[1]
    / "tests"
    / "du_lieu_mau"
)


def bang_tho():
    """Doc va ghep 5 bang du lieu mau Instacart."""

    orders = pd.read_csv(THU_MUC_MAU / "orders.csv")
    order_products = pd.read_csv(
        THU_MUC_MAU / "order_products__prior.csv"
    )
    products = pd.read_csv(THU_MUC_MAU / "products.csv")
    aisles = pd.read_csv(THU_MUC_MAU / "aisles.csv")
    departments = pd.read_csv(
        THU_MUC_MAU / "departments.csv"
    )

    bang = orders.merge(
        order_products,
        on="order_id",
        how="inner",
    )

    bang = bang.merge(
        products,
        on="product_id",
        how="left",
    )

    bang = bang.merge(
        aisles,
        on="aisle_id",
        how="left",
    )

    bang = bang.merge(
        departments,
        on="department_id",
        how="left",
    )

    return bang


def test_lam_sach_ket_qua_tren_du_lieu_mau():
    df = bang_tho()
    bang = lam_sach(df)

    assert isinstance(bang, pd.DataFrame)
    assert len(bang) > 0
    assert len(bang) <= len(df)

    assert "order_id" in bang.columns
    assert "product_id" in bang.columns


def test_lam_sach_khong_sua_bang_dau_vao():
    df = bang_tho()
    ban_sao = df.copy(deep=True)

    lam_sach(df)

    pd.testing.assert_frame_equal(df, ban_sao)


def test_lam_sach_goi_hai_lan_cho_ket_qua_bang_nhau():
    df = bang_tho()

    pd.testing.assert_frame_equal(
        lam_sach(df),
        lam_sach(df),
    )


def test_lam_sach_bang_rong():
    df = bang_tho()

    with pytest.raises(DuLieuRongError):
        lam_sach(df.iloc[0:0])


def test_lam_sach_thieu_cot_bat_buoc():
    df = bang_tho()

    with pytest.raises(ThieuCotError):
        lam_sach(df.drop(columns=["product_id"]))


def test_lam_sach_cot_toan_gia_tri_thieu():
    df = bang_tho()
    df["order_id"] = float("nan")

    with pytest.raises(CotToanThieuError):
        lam_sach(df)


def test_lam_sach_loai_bo_ban_ghi_trung():
    df = bang_tho()
    bang = lam_sach(df)

    assert not bang.duplicated(
        subset=["order_id", "product_id"]
    ).any()


def test_lam_sach_giu_cac_gia_tri_hop_le():
    df = bang_tho()
    bang = lam_sach(df)

    assert bang["order_id"].notna().all()
    assert bang["product_id"].notna().all()

    assert (bang["add_to_cart_order"].dropna() >= 1).all()
    assert bang["reordered"].dropna().isin([0, 1]).all()


def test_thong_ke_lam_sach_bang_da_sach():
    bang = lam_sach(bang_tho())
    ket_qua = thong_ke_lam_sach(bang, bang)

    assert set(ket_qua) == {
        "gia_tri_thieu",
        "ban_ghi_trung",
        "kieu_sai",
        "danh_muc_chuan_hoa",
        "gia_tri_ngoai_mien",
    }

    assert set(ket_qua.values()) == {0}


def test_thong_ke_lam_sach_thieu_cot():
    df = bang_tho()
    bang = lam_sach(df)

    with pytest.raises(ThieuCotError):
        thong_ke_lam_sach(
            df.drop(columns=["order_id"]),
            bang,
        )
