"""Kiem thu ve_bieu_do: so tep, kich thuoc anh, noi ghi, tinh xac dinh va cac ca bien."""

import struct

import pytest

from instacart import ve_bieu_do
from instacart.bieu_do import VeBieuDo
from instacart.lop_co_so import (CauHinhError, CotToanThieuError, DuLieuRongError,
                                 MienGiaTriError, ThieuCotError)


def kich_thuoc_anh(duong_dan) -> tuple[int, int]:
    """Doc (rong, cao) tu tieu de PNG, khong can thu vien anh."""
    return struct.unpack(">II", duong_dan.read_bytes()[16:24])


def test_ve_bieu_do_ghi_bon_tep_png_dung_kich_thuoc(bang_mau, dat_cau_hinh, tmp_path):
    cau_hinh = dat_cau_hinh()
    cac_tep = ve_bieu_do(bang_mau, tmp_path / "hinh")
    assert [p.name for p in cac_tep] == [f"{ten}.png" for ten in VeBieuDo.TEN_HINH]
    rong, cao = (int(x * cau_hinh["bieu_do"]["dpi"]) for x in cau_hinh["bieu_do"]["kich_thuoc"])
    for tep in cac_tep:
        assert tep.parent == tmp_path / "hinh"
        assert tep.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
        assert kich_thuoc_anh(tep) == (rong, cao)
        assert tep.stat().st_size > 10_000          # khong phai hinh trong


def test_ve_bieu_do_chi_ghi_vao_thu_muc_ra_va_nhan_chuoi_duong_dan(bang_mau, dat_cau_hinh,
                                                                    tmp_path):
    dat_cau_hinh()
    ve_bieu_do(bang_mau, str(tmp_path / "ket_qua" / "hinh"))
    assert [p.name for p in tmp_path.iterdir()] == ["ket_qua"]
    assert len(list((tmp_path / "ket_qua" / "hinh").iterdir())) == 4


def test_ve_bieu_do_chay_hai_lan_cho_tep_giong_het(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh()
    lan_1 = ve_bieu_do(bang_mau, tmp_path / "a")
    lan_2 = ve_bieu_do(bang_mau, tmp_path / "b")
    assert [p.read_bytes() for p in lan_1] == [p.read_bytes() for p in lan_2]


def test_ve_bieu_do_khong_sua_bang_dau_vao(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh()
    ban_sao = bang_mau.copy(deep=True)
    ve_bieu_do(bang_mau, tmp_path)
    assert bang_mau.equals(ban_sao)


def test_ve_bieu_do_bang_rong(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh()
    with pytest.raises(DuLieuRongError):
        ve_bieu_do(bang_mau.iloc[0:0], tmp_path)


def test_ve_bieu_do_thieu_cot_bat_buoc(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh()
    with pytest.raises(ThieuCotError):
        ve_bieu_do(bang_mau.drop(columns=["department"]), tmp_path)


def test_ve_bieu_do_cot_toan_gia_tri_thieu(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh()
    with pytest.raises(CotToanThieuError):
        ve_bieu_do(bang_mau.assign(reordered=float("nan")), tmp_path)


def test_ve_bieu_do_khong_nganh_nao_du_luot_mua(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh(so_luot_mua_toi_thieu=1000)
    with pytest.raises(DuLieuRongError):
        ve_bieu_do(bang_mau, tmp_path)


def test_ve_bieu_do_loi_thi_khong_ghi_tep_nao(bang_mau, dat_cau_hinh, tmp_path):
    """So ngay ngoai mien chi bi phat hien o hinh cuoi; khong duoc de lai hinh ve do."""
    dat_cau_hinh()
    bang = bang_mau.copy()
    bang.loc[2, "days_since_prior_order"] = 31
    with pytest.raises(MienGiaTriError):
        ve_bieu_do(bang, tmp_path / "hinh")
    assert not (tmp_path / "hinh").exists()


def test_ve_bieu_do_khong_don_nao_co_so_ngay_tu_lan_truoc(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh()
    with pytest.raises(DuLieuRongError):
        ve_bieu_do(bang_mau.assign(days_since_prior_order=float("nan")), tmp_path)


def test_ve_bieu_do_dpi_duoi_150_bi_tu_choi(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh(bieu_do={"dpi": 100})
    with pytest.raises(CauHinhError):
        ve_bieu_do(bang_mau, tmp_path)


def test_ve_bieu_do_so_ten_thu_khong_khop_mien_ngay(bang_mau, dat_cau_hinh, tmp_path):
    dat_cau_hinh(bieu_do={"ten_thu": ["Thu hai", "Thu ba"]})
    with pytest.raises(CauHinhError):
        ve_bieu_do(bang_mau, tmp_path)