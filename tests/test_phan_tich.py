"""Kiem thu noi dung bieu do: so lieu ve ra co dung khong, va co doc cau hinh yaml khong.

Bo sung cho test_bieu_do.py (so tep, kich thuoc, noi ghi, ca loi). Dung bang_mau tinh tay.
"""

import hashlib
import struct
import warnings

import numpy as np
import pandas as pd
import pytest

from instacart import ve_bieu_do
from instacart.bieu_do import VeBieuDo
from instacart.lop_co_so import DuLieuRongError, MienGiaTriError
from instacart.phan_tich import PhanTich


def tao(cau_hinh):
    """Tao bo ve dung cach pipeline goi: VeBieuDo(cau_hinh, PhanTich(cau_hinh))."""
    return VeBieuDo(cau_hinh, PhanTich(cau_hinh))


def kich_thuoc_anh(duong_dan) -> tuple[int, int]:
    return struct.unpack(">II", duong_dan.read_bytes()[16:24])


# ===================== doc cau hinh yaml (khong ghi cung) =====================

def test_khoi_tao_nhan_cau_hinh_va_phan_tich(dat_cau_hinh):
    cau_hinh = dat_cau_hinh()
    tao(cau_hinh)       # truoc day bao TypeError vi __init__ khong nhan tham so


def test_ten_thu_lay_tu_cau_hinh(bang_mau, dat_cau_hinh):
    cau_hinh = dat_cau_hinh(bieu_do={"ten_thu": list("ABCDEFG")})
    v = tao(cau_hinh)
    truc = v._ve_nhu_cau_theo_gio(v._phan_tich.ma_tran_nhu_cau(bang_mau)).axes[0]
    assert [t.get_text() for t in truc.get_yticklabels()] == list("ABCDEFG")
    assert "A" in truc.get_ylabel()


def test_dpi_va_kich_thuoc_lay_tu_cau_hinh(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh(bieu_do={"dpi": 200, "kich_thuoc": [8, 5]})
    for tep in ve_bieu_do(bang_mau, tmp_path):
        assert kich_thuoc_anh(tep) == (1600, 1000)


def test_dpi_dung_150_duoc_chap_nhan_va_149_bi_tu_choi(bang_mau, dat_cau_hinh, tmp_path):
    from instacart.lop_co_so import CauHinhError
    dat_cau_hinh(bieu_do={"dpi": 150})
    assert len(ve_bieu_do(bang_mau, tmp_path / "a")) == 4
    dat_cau_hinh(bieu_do={"dpi": 149})
    with pytest.raises(CauHinhError):
        ve_bieu_do(bang_mau, tmp_path / "b")


def test_nguong_luot_mua_dung_bien(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh(so_luot_mua_toi_thieu=7)        # chi 'dairy eggs' (7 dong) du dieu kien
    assert len(ve_bieu_do(bang_mau, tmp_path)) == 4
    dat_cau_hinh(so_luot_mua_toi_thieu=8)
    with pytest.raises(DuLieuRongError):
        ve_bieu_do(bang_mau, tmp_path / "khac")


# ===================== noi dung tung hinh =====================

def test_h1_danh_dau_dung_khung_cao_diem(bang_mau, dat_cau_hinh):
    cau_hinh = dat_cau_hinh()
    v = tao(cau_hinh)
    truc = v._ve_nhu_cau_theo_gio(v._phan_tich.ma_tran_nhu_cau(bang_mau)).axes[0]
    x, y = truc.lines[0].get_data()
    assert (x[0], y[0]) == (9, 0)                     # 9 gio, ma thu 0
    assert truc.images[0].get_array().max() == 5
    ten_thu = cau_hinh["bieu_do"]["ten_thu"]
    assert truc.get_yticklabels()[0].get_text() == ten_thu[0]
    assert truc.get_yticklabels()[6].get_text() == ten_thu[6]


def test_h2_do_dai_thanh_thu_tu_va_duong_trung_binh(bang_mau, dat_cau_hinh):
    v = tao(dat_cau_hinh())
    bang = v._phan_tich.bang_nhom_hang(bang_mau)
    truc = v._ve_ty_le_mua_lai(bang, float(bang_mau.reordered.mean())).axes[0]
    assert [p.get_width() for p in truc.patches] == pytest.approx([100 / 7, 400 / 6, 75])
    assert [t.get_text() for t in truc.get_yticklabels()] == ["dairy eggs", "snacks", "produce"]
    assert truc.get_xlim() == (0, 100)
    assert truc.lines[0].get_xdata()[0] == pytest.approx(8 / 17 * 100)


def test_h2_chi_lay_top_n_nganh(dat_cau_hinh):
    cau_hinh = dat_cau_hinh()
    top_n = cau_hinh["phan_tich"]["top_n"]
    n = top_n + 3
    bang = pd.DataFrame({"department": [f"n{i}" for i in range(n)],
                         "so_dong": range(2, n + 2), "ty_le_mua_lai": 0.5,
                         "he_so_bien_thien": 1.0})
    truc = tao(cau_hinh)._ve_ty_le_mua_lai(bang, 0.5).axes[0]
    assert len(truc.patches) == top_n
    assert "n0" not in [t.get_text() for t in truc.get_yticklabels()]   # nganh it nhat bi loai


def test_h3_nganh_bien_dong_on_dinh_va_thi_truong(bang_mau, dat_cau_hinh):
    v = tao(dat_cau_hinh())
    truc = v._ve_bien_dong_theo_thu(bang_mau, v._phan_tich.bang_nhom_hang(bang_mau)).axes[0]
    nhan = [d.get_label() for d in truc.lines]
    assert nhan[0].startswith("produce") and "biến động nhất" in nhan[0]
    assert nhan[1].startswith("dairy eggs") and "ổn định nhất" in nhan[1]
    assert nhan[2] == "Tất cả ngành"
    for d in truc.lines:
        assert np.sum(d.get_ydata()) == pytest.approx(100)
    assert truc.lines[0].get_ydata()[0] == pytest.approx(100)        # produce: het vao ma thu 0
    assert truc.lines[1].get_ydata() == pytest.approx([100 / 7] * 7)


def test_h3_chi_mot_nganh_du_dieu_kien_van_ve_duoc(bang_mau, dat_cau_hinh):
    v = tao(dat_cau_hinh())
    bang = v._phan_tich.bang_nhom_hang(bang_mau).query("department == 'snacks'")
    assert len(v._ve_bien_dong_theo_thu(bang_mau, bang).axes[0].lines) == 3


def test_h4_moi_don_dem_mot_lan(bang_mau, dat_cau_hinh):
    truc = tao(dat_cau_hinh())._ve_chu_ky_mua_lai(bang_mau).axes[0]
    cao = {round(p.get_x() + p.get_width() / 2): p.get_height() for p in truc.patches}
    assert (cao[0], cao[1], cao[2], cao[3]) == (0, 3, 2, 1)
    assert sum(cao.values()) == 6                    # 6 don co so ngay, khong tinh don dau


def test_h4_ngay_30_vao_nhom_chan(bang_mau, dat_cau_hinh):
    bang = bang_mau.copy()
    bang.loc[bang.order_id == 8, "days_since_prior_order"] = 30
    truc = tao(dat_cau_hinh())._ve_chu_ky_mua_lai(bang).axes[0]
    assert truc.patches[-1].get_height() == 1


# ===================== mien gia tri va tep dau ra =====================

@pytest.mark.parametrize("cot, gia_tri", [
    ("order_dow", 7), ("order_dow", -1),
    ("order_hour_of_day", 24), ("order_hour_of_day", -1),
    ("days_since_prior_order", 31), ("days_since_prior_order", -1),
])
def test_ngoai_mien_bi_tu_choi_va_khong_ghi_tep(bang_mau, dat_cau_hinh, tmp_path, cot, gia_tri):
    dat_cau_hinh()
    bang = bang_mau.copy()
    bang.loc[2, cot] = gia_tri
    with pytest.raises(MienGiaTriError):
        ve_bieu_do(bang, tmp_path / "hinh")
    assert not (tmp_path / "hinh").exists()


@pytest.mark.parametrize("cot, gia_tri", [
    ("order_dow", 0), ("order_dow", 6),
    ("order_hour_of_day", 0), ("order_hour_of_day", 23),
    ("days_since_prior_order", 0), ("days_since_prior_order", 30),
])
def test_gia_tri_dung_bien_van_hop_le(bang_mau, dat_cau_hinh, tmp_path, cot, gia_tri):
    dat_cau_hinh()
    bang = bang_mau.copy()
    bang.loc[2, cot] = gia_tri
    assert len(ve_bieu_do(bang, tmp_path)) == 4


@pytest.mark.parametrize("gia_tri", [2, -1])
def test_mua_lai_ngoai_mien_bi_tu_choi_va_khong_ghi_tep(bang_mau, dat_cau_hinh, tmp_path, gia_tri):
    dat_cau_hinh()
    with pytest.raises(MienGiaTriError):
        ve_bieu_do(bang_mau.assign(reordered=gia_tri), tmp_path / "hinh")
    assert not (tmp_path / "hinh").exists()


def test_mua_lai_chi_gom_0_va_1_van_hop_le(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh()
    assert len(ve_bieu_do(bang_mau.assign(reordered=1), tmp_path)) == 4


def test_xao_tron_dong_va_doi_index_van_cho_tep_giong_het(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh()
    goc = ve_bieu_do(bang_mau, tmp_path / "a")
    khac = bang_mau.sample(frac=1, random_state=0)
    khac.index = range(100, 100 + len(khac))
    assert [p.read_bytes() for p in goc] == [p.read_bytes() for p in ve_bieu_do(khac, tmp_path / "b")]


def test_bon_hinh_khac_nhau(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh()
    cac_tep = ve_bieu_do(bang_mau, tmp_path)
    assert len({hashlib.sha256(p.read_bytes()).hexdigest() for p in cac_tep}) == 4


def test_khong_canh_bao_thieu_glyph_va_khong_dung_pyplot(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        ve_bieu_do(bang_mau, tmp_path)
    import matplotlib.pyplot as plt
    assert plt.get_fignums() == []


def test_thu_muc_ra_la_mot_tep(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh()
    tep = tmp_path / "x"
    tep.write_text("a")
    with pytest.raises(OSError):
        ve_bieu_do(bang_mau, tep)
