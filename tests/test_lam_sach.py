"""Kiem thu lam_sach va thong_ke_lam_sach Instacart."""

from pathlib import Path

import pandas as pd
import pytest

from src.instacart import lam_sach, thong_ke_lam_sach
from src.instacart.lam_sach import (
    LamSach,
    ThieuCotError,
    DuLieuRongError,
)


# ============================================================
# DUONG DAN VA DU LIEU MAU
# ============================================================

THU_MUC_MAU = (
    Path(__file__).resolve().parents[1]
    / "tests"
    / "du_lieu_mau"
)


def bang_tho():
    """Doc va ghep 5 bang du lieu mau Instacart."""

    orders = pd.read_csv(
        THU_MUC_MAU / "orders.csv"
    )

    order_products = pd.read_csv(
        THU_MUC_MAU / "order_products__prior.csv"
    )

    products = pd.read_csv(
        THU_MUC_MAU / "products.csv"
    )

    aisles = pd.read_csv(
        THU_MUC_MAU / "aisles.csv"
    )

    departments = pd.read_csv(
        THU_MUC_MAU / "departments.csv"
    )

    bang = orders.merge(
        order_products,
        on="order_id",
        how="left",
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


# ============================================================
# KIEM THU LAM SACH DU LIEU
# ============================================================

def test_lam_sach_ket_qua_tren_du_lieu_mau():
    """Kiem tra ket qua lam sach tren du lieu mau."""

    df = bang_tho()
    bang = lam_sach(df)

    assert isinstance(bang, pd.DataFrame)
    assert len(bang) > 0
    assert len(bang) <= len(df)

    assert "order_id" in bang.columns
    assert "product_id" in bang.columns


def test_lam_sach_khong_sua_bang_dau_vao():
    """Kiem tra ham lam sach khong thay doi bang goc."""

    df = bang_tho()
    ban_sao = df.copy(deep=True)

    lam_sach(df)

    pd.testing.assert_frame_equal(
        df,
        ban_sao,
    )


def test_lam_sach_goi_hai_lan_cho_ket_qua_bang_nhau():
    """Kiem tra tinh nhat quan khi goi ham hai lan."""

    df = bang_tho()

    bang_1 = lam_sach(df)
    bang_2 = lam_sach(df)

    pd.testing.assert_frame_equal(
        bang_1,
        bang_2,
    )


def test_lam_sach_bang_rong():
    """Kiem tra loi khi bang dau vao khong co dong."""

    df = bang_tho()

    with pytest.raises(DuLieuRongError):
        lam_sach(df.iloc[0:0])


def test_lam_sach_thieu_cot_bat_buoc():
    """Kiem tra loi khi thieu cot bat buoc."""

    df = bang_tho()

    df = df.drop(
        columns=["product_id"]
    )

    with pytest.raises(ThieuCotError):
        lam_sach(df)


def test_lam_sach_cot_toan_gia_tri_thieu():
    """Kiem tra dong co cot toan gia tri thieu bi xoa."""

    df = bang_tho()
    df["order_id"] = float("nan")

    bang = lam_sach(df)

    assert bang.empty


def test_lam_sach_xoa_dong_con_gia_tri_thieu():
    """Kiem tra xoa dong con gia tri thieu o bat ky cot nao."""

    df = bang_tho()

    vi_tri = df.index[
        df["product_name"].notna()
    ][0]

    df.loc[
        vi_tri,
        "product_name",
    ] = float("nan")

    bang = lam_sach(df)

    assert not bang["product_name"].isna().any()


def test_lam_sach_loai_bo_ban_ghi_trung():
    """Kiem tra khong con ban ghi trung theo ma don va ma san pham."""

    df = bang_tho()
    bang = lam_sach(df)

    assert not bang.duplicated(
        subset=["order_id", "product_id"]
    ).any()


def test_lam_sach_giu_cac_gia_tri_hop_le():
    """Kiem tra cac gia tri sau lam sach nam trong mien hop le."""

    df = bang_tho()
    bang = lam_sach(df)

    assert bang["order_id"].notna().all()
    assert bang["product_id"].notna().all()

    assert (
        bang["add_to_cart_order"].dropna() >= 1
    ).all()

    assert (
        bang["reordered"].dropna().isin([0, 1])
    ).all()

    assert (
        bang["order_dow"].dropna().between(0, 6)
    ).all()

    assert (
        bang["order_hour_of_day"].dropna().between(0, 23)
    ).all()


# ============================================================
# KIEM THU XU LY DAYS_SINCE_PRIOR_ORDER
# ============================================================

def test_lam_sach_thay_ngay_thieu_bang_0():
    """Kiem tra gia tri ngay thieu duoc thay bang 0."""

    df = bang_tho()

    vi_tri = df.index[
        df["product_id"].notna()
        & df["days_since_prior_order"].notna()
    ][0]

    ma_don = df.loc[vi_tri, "order_id"]
    ma_san_pham = df.loc[vi_tri, "product_id"]

    df.loc[
        vi_tri,
        "days_since_prior_order",
    ] = float("nan")

    bang = lam_sach(df)

    dong = bang[
        (bang["order_id"] == ma_don)
        & (bang["product_id"] == ma_san_pham)
    ]

    assert len(dong) == 1
    assert dong.iloc[0]["days_since_prior_order"] == 0
    assert bang["days_since_prior_order"].notna().all()


def test_lam_sach_ep_kieu_ngay_sang_int64():
    """Kiem tra cot ngay duoc chuyen sang int64."""

    df = bang_tho()
    bang = lam_sach(df)

    assert (
        bang["days_since_prior_order"].dtype == "int64"
    )


def test_lam_sach_loai_bo_ngay_khong_chuyen_duoc_sang_so():
    """Kiem tra dong co gia tri ngay khong chuyen duoc bi loai."""

    df = bang_tho()

    vi_tri = df.index[
        df["product_id"].notna()
        & df["days_since_prior_order"].notna()
    ][0]

    ma_don = df.loc[vi_tri, "order_id"]
    ma_san_pham = df.loc[vi_tri, "product_id"]

    df["days_since_prior_order"] = (
        df["days_since_prior_order"].astype(object)
    )

    df.loc[
        vi_tri,
        "days_since_prior_order",
    ] = "abc"

    bang = lam_sach(df)

    dong = bang[
        (bang["order_id"] == ma_don)
        & (bang["product_id"] == ma_san_pham)
    ]

    assert dong.empty


def test_lam_sach_loai_bo_ngay_khong_phai_so_nguyen():
    """Kiem tra dong co ngay thap phan bi loai."""

    df = bang_tho()

    vi_tri = df.index[
        df["product_id"].notna()
        & df["days_since_prior_order"].notna()
    ][0]

    ma_don = df.loc[vi_tri, "order_id"]
    ma_san_pham = df.loc[vi_tri, "product_id"]

    df["days_since_prior_order"] = (
        df["days_since_prior_order"].astype(object)
    )

    df.loc[
        vi_tri,
        "days_since_prior_order",
    ] = "5.5"

    bang = lam_sach(df)

    dong = bang[
        (bang["order_id"] == ma_don)
        & (bang["product_id"] == ma_san_pham)
    ]

    assert dong.empty


# ============================================================
# KIEM THU EP KIEU CAC COT SO
# ============================================================

def test_lam_sach_ep_kieu_cac_cot_so():
    """Kiem tra cac cot so co kieu du lieu so."""

    df = bang_tho()
    bang = lam_sach(df)

    for cot in LamSach.COT_SO:
        if cot in bang.columns:
            assert pd.api.types.is_numeric_dtype(
                bang[cot]
            )


def test_lam_sach_chuyen_so_thuc_nguyen_sang_so_nguyen():
    """Kiem tra gia tri 102.0 duoc chuyen thanh 102."""

    df = bang_tho()

    vi_tri = df.index[
        df["product_id"].notna()
    ][0]

    df["order_number"] = (
        df["order_number"].astype(object)
    )

    df.loc[
        vi_tri,
        "order_number",
    ] = 102.0

    bang = lam_sach(df)

    assert bang["order_number"].dtype == "int64"
    assert 102 in bang["order_number"].values


def test_lam_sach_loai_bo_gia_tri_khong_chuyen_duoc():
    """Kiem tra dong co gia tri khong chuyen duoc bi loai."""

    df = bang_tho()

    vi_tri = df.index[
        df["product_id"].notna()
    ][0]

    ma_don = df.loc[vi_tri, "order_id"]
    ma_san_pham = df.loc[vi_tri, "product_id"]

    df["order_number"] = (
        df["order_number"].astype(object)
    )

    df.loc[
        vi_tri,
        "order_number",
    ] = "abc"

    bang = lam_sach(df)

    dong = bang[
        (bang["order_id"] == ma_don)
        & (bang["product_id"] == ma_san_pham)
    ]

    assert dong.empty


def test_lam_sach_loai_bo_gia_tri_thap_phan_o_cot_so_nguyen():
    """Kiem tra dong co gia tri thap phan bi loai."""

    df = bang_tho()

    vi_tri = df.index[
        df["product_id"].notna()
    ][0]

    ma_don = df.loc[vi_tri, "order_id"]
    ma_san_pham = df.loc[vi_tri, "product_id"]

    df["order_number"] = (
        df["order_number"].astype(object)
    )

    df.loc[
        vi_tri,
        "order_number",
    ] = 102.5

    bang = lam_sach(df)

    dong = bang[
        (bang["order_id"] == ma_don)
        & (bang["product_id"] == ma_san_pham)
    ]

    assert dong.empty


# ============================================================
# KIEM THU GIA TRI NGOAI MIEN
# ============================================================

def test_lam_sach_loai_bo_gia_tri_nho_hon_mien():
    """Kiem tra dong co gia tri nho hon mien hop le bi loai."""

    df = bang_tho()

    vi_tri = df.index[
        df["product_id"].notna()
    ][0]

    ma_don = df.loc[vi_tri, "order_id"]
    ma_san_pham = df.loc[vi_tri, "product_id"]

    df.loc[
        vi_tri,
        "order_dow",
    ] = -1

    bang = lam_sach(df)

    dong = bang[
        (bang["order_id"] == ma_don)
        & (bang["product_id"] == ma_san_pham)
    ]

    assert dong.empty


def test_lam_sach_loai_bo_gia_tri_lon_hon_mien():
    """Kiem tra dong co gia tri lon hon mien hop le bi loai."""

    df = bang_tho()

    vi_tri = df.index[
        df["product_id"].notna()
    ][0]

    ma_don = df.loc[vi_tri, "order_id"]
    ma_san_pham = df.loc[vi_tri, "product_id"]

    df.loc[
        vi_tri,
        "order_dow",
    ] = 8

    bang = lam_sach(df)

    dong = bang[
        (bang["order_id"] == ma_don)
        & (bang["product_id"] == ma_san_pham)
    ]

    assert dong.empty


# ============================================================
# KIEM THU THONG KE LAM SACH
# ============================================================

def test_thong_ke_lam_sach_bang_da_sach():
    """Kiem tra thong ke khi bang da duoc lam sach."""

    bang = lam_sach(bang_tho())

    ket_qua = thong_ke_lam_sach(
        bang,
        bang,
    )

    assert len(ket_qua) == 12
    assert all(value == 0 for value in ket_qua.values())


def test_thong_ke_lam_sach_thieu_cot():
    """Kiem tra loi thong ke khi thieu cot bat buoc."""

    df = bang_tho()
    bang = lam_sach(df)

    df_thieu_cot = df.drop(
        columns=["order_id"]
    )

    with pytest.raises(ThieuCotError):
        thong_ke_lam_sach(
            df_thieu_cot,
            bang,
        )
