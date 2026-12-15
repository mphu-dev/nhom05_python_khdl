"""Kiem thu tong_hop va tra_loi_cau_hoi."""

import pytest

from conftest import tao_bang_lon
from gia_thue import tong_hop, tra_loi_cau_hoi
from gia_thue.lop_co_so import DuLieuRongError, ThieuCotError


def test_tong_hop_theo_quan_dem_dung_so_tin(bang_sach):
    bang = tong_hop(bang_sach, ["quan"]).set_index("quan")
    assert bang.loc["Quan 1", "so_tin"] == 2
    assert bang.loc["Quan 1", "gia_trung_vi"] == 11_750_000
    assert bang.loc["Quan 1", "tin_tren_10000_dan"] == pytest.approx(2 / 100000 * 10000)


def test_tong_hop_thieu_cot_nhom(bang_sach):
    with pytest.raises(ThieuCotError):
        tong_hop(bang_sach, ["khong_co_cot_nay"])


def test_tra_loi_cau_hoi_xep_hang_quan():
    kq = tra_loi_cau_hoi(tao_bang_lon())
    assert kq["quan_cao_nhat"] == "Quan 1" and kq["quan_thap_nhat"] == "Binh Chanh"
    assert kq["ty_so_cao_tren_thap"] == round(12_019_500 / 4_019_500, 2)
    assert kq["so_quan_xep_hang"] == 3


def test_tra_loi_cau_hoi_bang_rong(bang_sach):
    with pytest.raises(DuLieuRongError):
        tra_loi_cau_hoi(bang_sach.iloc[0:0])


def test_tra_loi_cau_hoi_khong_quan_du_so_tin(bang_sach):
    with pytest.raises(DuLieuRongError):
        tra_loi_cau_hoi(bang_sach)
