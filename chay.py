"""Diem vao duy nhat cua chuong trinh: chay tung giai doan hoac tat ca.

De tai: hanh vi mua sam va xu huong mua lai san pham tren Instacart.
"""

from __future__ import annotations

import argparse
import json
import logging
import platform
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from instacart.bieu_do import VeBieuDo  # noqa: E402
from instacart.cau_hinh import CauHinh  # noqa: E402
from instacart.lam_sach import LamSach, ThongKeLamSach  # noqa: E402
from instacart.lop_co_so import DuLieuRongError, LoiDuAn, ThieuCotError, ThieuTepError  # noqa: E402
from instacart.nap import BoNap  # noqa: E402
from instacart.phan_tich import PhanTich, TomTat  # noqa: E402

GIAI_DOAN = ["nap", "lam-sach", "phan-tich", "bieu-do"]
NHAT_KY = logging.getLogger("chay")


def _sang_json(gia_tri: object) -> object:
    """Doi kieu numpy/pandas sang kieu Python de json ghi duoc."""
    if hasattr(gia_tri, "item"):
        return gia_tri.item()
    return str(gia_tri)


def _ghi_json(duong_dan: Path, du_lieu: object) -> None:
    """Ghi json co dau tieng Viet, tao thu muc cha neu chua co."""
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    duong_dan.write_text(json.dumps(du_lieu, ensure_ascii=False, indent=2,
                                    default=_sang_json), encoding="utf-8")


class DieuPhoi:
    """Chay tung giai doan, noi cac giai doan voi nhau qua tep trung gian."""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Tao bo dieu phoi.

        Tham so:
            cau_hinh: cau hinh cua du an.

        Tra ve:
            Khong co.

        Ngoai le:
            Khong co.
        """
        self._cau_hinh = cau_hinh
        self._bat_dau = time.perf_counter()
        
    def thoi_gian_chay(self) -> float:
        """So giay tu luc tao bo dieu phoi."""
        return time.perf_counter() - self._bat_dau
        
    def _tep(self, loai: str, khoa: str) -> Path:
        """Duong dan tep trung gian (hoac tep sach) theo ten trong cau hinh."""
        ten = self._cau_hinh["tep_sach"] if khoa == "tep_sach" else (
            self._cau_hinh["tep_trung_gian"][khoa])
        return self._cau_hinh.duong_dan(loai) / ten

    def _doc(self, duong_dan: Path, **tuy_chon: object) -> pd.DataFrame:
        """Doc mot tep csv trung gian, bao ro tep nao thieu."""
        if not duong_dan.is_file():
            raise ThieuTepError(f"Chua co {duong_dan}; hay chay giai doan truoc do")
        return pd.read_csv(duong_dan, **tuy_chon)

    def nap(self) -> None:
        """Giai doan nap: doc va ghep cac tep Instacart trong data/raw thanh mot bang."""
        bang = BoNap.tu_cau_hinh(self._cau_hinh, self._cau_hinh.duong_dan("raw")).nap()
        dich = self._tep("interim", "da_nap")
        dich.parent.mkdir(parents=True, exist_ok=True)
        bang.to_csv(dich, index=False)
        NHAT_KY.info("Nap xong: %d dong, %d cot", len(bang), bang.shape[1])

    def lam_sach(self) -> None:
        """Giai doan lam sach: ghi bang sach vao data/processed va thong ke vao data/interim."""
        truoc = self._doc(self._tep("interim", "da_nap"))
        sau = LamSach(self._cau_hinh).lam_sach(truoc)
        thong_ke = ThongKeLamSach(self._cau_hinh).dem(truoc, sau)
        dich = self._tep("processed", "tep_sach")
        dich.parent.mkdir(parents=True, exist_ok=True)
        sau.to_csv(dich, index=False)
        so_lieu = {"so_dong_tho": len(truoc), "so_dong_sach": len(sau),
                   "thong_ke_lam_sach": thong_ke}
        _ghi_json(self._tep("interim", "thong_ke"), so_lieu)
        NHAT_KY.info("Lam sach xong: %s", thong_ke)

    def _doc_sach(self) -> pd.DataFrame:
        """Doc bang sach."""
        return self._doc(self._tep("processed", "tep_sach"))

    def phan_tich(self) -> None:
        """Giai doan phan tich: ghi cac bang tong hop khai bao trong cau hinh va con so tra loi."""
        sach = self._doc_sach()
        phan_tich = PhanTich(self._cau_hinh)
        cot = self._cau_hinh["cot"]
        thu_muc = self._cau_hinh.duong_dan("bang")
        thu_muc.mkdir(parents=True, exist_ok=True)
        for muc in self._cau_hinh["bang_tong_hop"]:
            nhom = [cot[khoa] for khoa in muc["nhom"]]
            phan_tich.tong_hop(sach, nhom).to_csv(thu_muc / muc["tep"], index=False)
            NHAT_KY.info("Da ghi bang %s (nhom theo %s)", muc["tep"], nhom)
        ket_qua = phan_tich.tra_loi(sach)
        _ghi_json(self._tep("interim", "ket_qua"), ket_qua)
        NHAT_KY.info("Phan tich xong: %s", ket_qua)

    def bieu_do(self) -> None:
        """Giai doan bieu do: ve hinh va ghi ket_qua/tom_tat.json."""
        sach = self._doc_sach()
        hinh = VeBieuDo(self._cau_hinh, PhanTich(self._cau_hinh)).ve(
            sach, self._cau_hinh.duong_dan("hinh"))
        thong_ke = json.loads(self._tep("interim", "thong_ke").read_text(encoding="utf-8"))
        ket_qua = json.loads(self._tep("interim", "ket_qua").read_text(encoding="utf-8"))
        goc = self._cau_hinh.goc
        bang = sorted(self._cau_hinh.duong_dan("bang").glob("*.csv"))
        tom_tat = TomTat(self._cau_hinh)
        noi_dung = tom_tat.lap({
            **thong_ke, "ket_qua": ket_qua,
            "hinh": [p.relative_to(goc).as_posix() for p in hinh],
            "bang": [p.relative_to(goc).as_posix() for p in bang],
            "phien_ban_python": platform.python_version(),
            "thoi_gian_chay_giay": round(time.perf_counter() - self._bat_dau, 1)})
        tom_tat.ghi(noi_dung, self._cau_hinh.duong_dan("tom_tat"))
        NHAT_KY.info("Bieu do xong: %d hinh", len(hinh))

    def chay(self, giai_doan: str) -> None:
        """Chay mot giai doan hoac tat ca, in dong [xong] sau moi giai doan."""
        cac_buoc = {"nap": self.nap, "lam-sach": self.lam_sach,
                    "phan-tich": self.phan_tich, "bieu-do": self.bieu_do}
        for ten in (GIAI_DOAN if giai_doan == "tat-ca" else [giai_doan]):
            NHAT_KY.info("Bat dau giai doan %s luc %s", ten, TomTat.thoi_diem())
            cac_buoc[ten]()
            print(f"[xong] {ten}")

def chay_nap(cau_hinh: CauHinh) -> None:
    """Chay giai doan nap (doc, ghep, loc tap, lay mau) rieng le."""
    DieuPhoi(cau_hinh).nap()


def chay_lam_sach(cau_hinh: CauHinh) -> None:
    """Chay giai doan lam sach rieng le (can da chay nap)."""
    DieuPhoi(cau_hinh).lam_sach()


def chay_phan_tich(cau_hinh: CauHinh) -> None:
    """Chay giai doan phan tich rieng le (can da chay lam sach)."""
    DieuPhoi(cau_hinh).phan_tich()


def chay_bieu_do(cau_hinh: CauHinh) -> None:
    """Chay giai doan bieu do rieng le (can da chay phan tich)."""
    DieuPhoi(cau_hinh).bieu_do()

def doc_tham_so(argv: list[str] | None = None) -> argparse.Namespace:
    """Doc tham so dong lenh; gia tri --giai-doan khong hop le thi thoat voi ma khac 0."""
    boc = argparse.ArgumentParser(
        description="Phan tich hanh vi mua sam va xu huong mua lai tren Instacart")
    boc.add_argument("--giai-doan", required=True, choices=GIAI_DOAN + ["tat-ca"])
    boc.add_argument("--cau-hinh", default="cau_hinh.yaml")
    return boc.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Chay chuong trinh; tra ve 0 neu thanh cong, khac 0 neu co loi."""
    tham_so = doc_tham_so(argv)
    try:
        cau_hinh = CauHinh.tu_tep(Path(tham_so.cau_hinh))
        random.seed(cau_hinh.seed)
        np.random.seed(cau_hinh.seed)
        tep_nhat_ky = cau_hinh.duong_dan("nhat_ky")
        tep_nhat_ky.parent.mkdir(parents=True, exist_ok=True)
        che_do = "w" if tham_so.giai_doan in ("nap", "tat-ca") else "a"
        logging.basicConfig(filename=tep_nhat_ky, filemode=che_do, encoding="utf-8",
                            level=logging.INFO,
                            format="%(asctime)s %(name)s %(levelname)s %(message)s")
        DieuPhoi(cau_hinh).chay(tham_so.giai_doan)
    except (LoiDuAn, OSError, ValueError, KeyError) as loi:
        print(f"Loi: {type(loi).__name__}: {loi}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
