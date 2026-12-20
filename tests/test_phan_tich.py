"""Kiem thu tong_hop, tra_loi_cau_hoi, lop PhanTich va lop TomTat tren bang mau tinh tay."""

import json
import math

import pandas as pd
import pytest

from instacart import tong_hop, tra_loi_cau_hoi
from instacart.lop_co_so import (
    CotToanThieuError,
    DuLieuRongError,
    MienGiaTriError,
    ThieuCotError,
)
from instacart.phan_tich import PhanTich, TomTat


# Tong hop
def test_tong_hop_theo_nhom_hang_dem_dung(bang_mau, dat_cau_hinh):
    dat_cau_hinh()
    bang = tong_hop(bang_mau, ["department"]).set_index("department")
    assert bang["so_dong"].to_dict() == {"dairy eggs": 7, "produce": 4, "snacks": 6}
    assert bang["so_don"].to_dict() == {"dairy eggs": 7, "produce": 2, "snacks": 3}
    assert bang["ty_le_mua_lai"]["produce"] == pytest.approx(3 / 4)
    assert bang["ty_le_mua_lai"]["dairy eggs"] == pytest.approx(1 / 7)
    assert bang["so_sp_tren_don"]["snacks"] == pytest.approx(2.0)
    assert bang["chu_ky_mua_lai_trung_vi"]["dairy eggs"] == pytest.approx(1.5)
    assert math.isnan(bang["chu_ky_mua_lai_trung_vi"]["produce"])  # chi co don dau tien


def test_tong_hop_theo_ngay_va_gio_nhom_hai_cot(bang_mau, dat_cau_hinh):
    dat_cau_hinh()
    bang = tong_hop(bang_mau, ["order_dow", "order_hour_of_day"])
    khung_dinh = bang[(bang["order_dow"] == 0) & (bang["order_hour_of_day"] == 9)].iloc[0]
    assert (khung_dinh["so_dong"], khung_dinh["so_don"]) == (5, 2)
    assert khung_dinh["ty_le_mua_lai"] == pytest.approx(3 / 5)
    assert bang["so_dong"].sum() == 17


def test_tong_hop_thieu_cot_nhom(bang_mau, dat_cau_hinh):
    dat_cau_hinh()
    with pytest.raises(ThieuCotError):
        tong_hop(bang_mau, ["khong_co_cot_nay"])


def test_tong_hop_danh_sach_nhom_rong(bang_mau, dat_cau_hinh):
    dat_cau_hinh()
    with pytest.raises(ThieuCotError):
        tong_hop(bang_mau, [])


def test_tong_hop_bang_rong(bang_mau, dat_cau_hinh):
    dat_cau_hinh()
    with pytest.raises(DuLieuRongError):
        tong_hop(bang_mau.iloc[0:0], ["department"])


def test_tong_hop_cot_mua_lai_toan_thieu(bang_mau, dat_cau_hinh):
    dat_cau_hinh()
    with pytest.raises(CotToanThieuError):
        tong_hop(bang_mau.assign(reordered=float("nan")), ["department"])


# Tra loi cau hoi
def test_tra_loi_cau_hoi_so_tinh_tay_tren_bang_mau(bang_mau, dat_cau_hinh):
    dat_cau_hinh(so_luot_mua_toi_thieu=2)
    kq = tra_loi_cau_hoi(bang_mau)
    assert (kq["so_dong"], kq["so_don"], kq["so_nhom_xep_hang"]) == (17, 8, 3)
    assert (kq["ngay_cao_diem"], kq["gio_cao_diem"], kq["so_dong_khung_cao_diem"]) == (0, 9, 5)
    assert kq["ty_so_dinh_tren_trung_binh"] == round(5 / (17 / 168), 2)  # = 49,41
    assert (kq["nhom_bien_dong_nhat"], kq["he_so_bien_thien_cao_nhat"]) == ("produce", 2.4495)
    assert (kq["nhom_on_dinh_nhat"], kq["he_so_bien_thien_thap_nhat"]) == ("dairy eggs", 0.0)
    assert (kq["nhom_mua_lai_cao_nhat"], kq["ty_le_mua_lai_cao_nhat"]) == ("produce", 0.75)
    assert (kq["nhom_mua_lai_thap_nhat"], kq["ty_le_mua_lai_thap_nhat"]) == ("dairy eggs", 0.1429)
    assert kq["ty_le_mua_lai_chung"] == round(8 / 17, 4)


def test_tra_loi_cau_hoi_nguong_lay_tu_cau_hinh(bang_mau, dat_cau_hinh):
    dat_cau_hinh(so_luot_mua_toi_thieu=5)  # 'produce' chi co 4 dong nen bi loai khoi xep hang
    kq = tra_loi_cau_hoi(bang_mau)
    assert kq["so_nhom_xep_hang"] == 2
    assert kq["nhom_bien_dong_nhat"] == "snacks"
    assert kq["he_so_bien_thien_cao_nhat"] == round(math.sqrt(4 / 3), 4)
    assert kq["nhom_mua_lai_cao_nhat"] == "snacks"


def test_tra_loi_cau_hoi_ghi_duoc_ra_json(bang_mau, dat_cau_hinh):
    dat_cau_hinh()
    kq = tra_loi_cau_hoi(bang_mau)
    assert json.loads(json.dumps(kq)) == kq  # chi co kieu Python thuan


def test_tra_loi_cau_hoi_khong_sua_bang_dau_vao(bang_mau, dat_cau_hinh):
    dat_cau_hinh()
    ban_sao = bang_mau.copy(deep=True)
    tra_loi_cau_hoi(bang_mau)
    pd.testing.assert_frame_equal(bang_mau, ban_sao)


def test_tra_loi_cau_hoi_bang_rong(bang_mau, dat_cau_hinh):
    dat_cau_hinh()
    with pytest.raises(DuLieuRongError):
        tra_loi_cau_hoi(bang_mau.iloc[0:0])


def test_tra_loi_cau_hoi_thieu_cot_bat_buoc(bang_mau, dat_cau_hinh):
    dat_cau_hinh()
    with pytest.raises(ThieuCotError):
        tra_loi_cau_hoi(bang_mau.drop(columns=["department"]))


def test_tra_loi_cau_hoi_cot_gio_toan_thieu(bang_mau, dat_cau_hinh):
    dat_cau_hinh()
    with pytest.raises(CotToanThieuError):
        tra_loi_cau_hoi(bang_mau.assign(order_hour_of_day=float("nan")))


def test_tra_loi_cau_hoi_ngay_ngoai_mien(bang_mau, dat_cau_hinh):
    dat_cau_hinh()
    bang = bang_mau.copy()
    bang.loc[0, "order_dow"] = 7
    with pytest.raises(MienGiaTriError):
        tra_loi_cau_hoi(bang)


def test_tra_loi_cau_hoi_khong_nhom_nao_du_dong(bang_mau, dat_cau_hinh):
    dat_cau_hinh(so_luot_mua_toi_thieu=1000)
    with pytest.raises(DuLieuRongError):
        tra_loi_cau_hoi(bang_mau)


# Phan tich
def test_ma_tran_nhu_cau_du_7_ngay_24_gio_o_trong_bang_0(bang_mau, dat_cau_hinh):
    ma_tran = PhanTich(dat_cau_hinh()).ma_tran_nhu_cau(bang_mau)
    assert ma_tran.shape == (7, 24)
    assert int(ma_tran.to_numpy().sum()) == 17
    assert (ma_tran.loc[0, 9], ma_tran.loc[1, 10], ma_tran.loc[6, 18]) == (5, 3, 1)
    assert ma_tran.loc[3, 3] == 0


def test_bang_nhom_hang_he_so_bien_thien_tinh_tay(bang_mau, dat_cau_hinh):
    bang = PhanTich(dat_cau_hinh()).bang_nhom_hang(bang_mau).set_index("department")
    assert bang["he_so_bien_thien"]["produce"] == pytest.approx(math.sqrt(6))
    assert bang["he_so_bien_thien"]["dairy eggs"] == pytest.approx(0.0)
    assert bang["he_so_bien_thien"]["snacks"] == pytest.approx(math.sqrt(4 / 3))
    assert bang["ty_trong"].sum() == pytest.approx(1.0)


# Tom tat
def test_tom_tat_lap_du_khoa_cap_ngoai_cung(dat_cau_hinh):
    so_lieu = {
        "so_dong_tho": 10,
        "so_dong_sach": 9,
        "thong_ke_lam_sach": {},
        "ket_qua": {},
        "hinh": [],
        "bang": [],
        "phien_ban_python": "3.12",
        "thoi_gian_chay_giay": 1.0,
    }
    tom_tat = TomTat(dat_cau_hinh()).lap(so_lieu)
    assert {"nhom", "thanh_vien", "cau_hoi", "nguon_du_lieu", "seed"} <= set(tom_tat)
    assert tom_tat["nguon_du_lieu"][0]["duong_dan"] == "data/raw/orders.csv"


def test_tom_tat_ghi_tep_utf8_va_tao_thu_muc_cha(dat_cau_hinh, tmp_path):
    dich = tmp_path / "ket_qua" / "tom_tat.json"
    TomTat(dat_cau_hinh()).ghi({"cau_hoi": "Nhu cầu mua sắm?"}, dich)
    assert json.loads(dich.read_text(encoding="utf-8")) == {"cau_hoi": "Nhu cầu mua sắm?"}
