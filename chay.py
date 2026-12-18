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
from instacart.lop_co_so import CauHinhError, LoiDuAn, ThieuTepError  # noqa: E402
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
    duong_dan.write_text(
        json.dumps(du_lieu, ensure_ascii=False, indent=2, default=_sang_json),
        encoding="utf-8",
    )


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
        ten = (
            self._cau_hinh["tep_sach"]
            if khoa == "tep_sach"
            else self._cau_hinh["tep_trung_gian"][khoa]
        )
        return self._cau_hinh.duong_dan(loai) / ten

    def _doc(self, duong_dan: Path, **tuy_chon: object) -> pd.DataFrame:
        """Doc mot tep csv trung gian, bao ro tep nao thieu."""
        if not duong_dan.is_file():
            raise ThieuTepError(f"Chua co {duong_dan}; hay chay giai doan truoc do")
        return pd.read_csv(duong_dan, **tuy_chon)

    def _lay_mau(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Lay mau theo khach hang voi seed co dinh (khong loc tap_su_dung)."""
        muc_lay_mau = self._cau_hinh._du_lieu.get("lay_mau") or {}
        ti_le = muc_lay_mau.get("ti_le_khach_hang")
        cot_khach = self._cau_hinh["cot"]["ma_khach"]
        if ti_le is None or cot_khach not in bang.columns:
            return bang
        if not (0 < float(ti_le) <= 1):
            raise CauHinhError(
                f"lay_mau.ti_le_khach_hang phai nam trong (0, 1], nhan duoc: {ti_le}"
            )
        if float(ti_le) >= 1.0:
            return bang

        truoc = len(bang)
        khach_duy_nhat = np.sort(bang[cot_khach].dropna().unique())
        so_khach = max(1, int(round(len(khach_duy_nhat) * float(ti_le))))
        bo_ngau_nhien = np.random.default_rng(self._cau_hinh.seed)
        khach_chon = bo_ngau_nhien.choice(khach_duy_nhat, size=so_khach, replace=False)
        ket_qua = bang[bang[cot_khach].isin(khach_chon)].reset_index(drop=True)
        NHAT_KY.info(
            "Lay mau khach hang (ti_le=%s, seed=%d): %d/%d khach, %d -> %d dong",
            ti_le,
            self._cau_hinh.seed,
            so_khach,
            len(khach_duy_nhat),
            truoc,
            len(ket_qua),
        )
        return ket_qua

    def _duong_dan_tuong_doi(self, duong_dan: Path) -> str:
        """Chuyen duong dan sang dang tuong doi POSIX tinh tu goc kho."""
        try:
            return duong_dan.resolve().relative_to(self._cau_hinh.goc.resolve()).as_posix()
        except ValueError:
            return duong_dan.as_posix()

    def nap(self) -> None:
        """Giai doan nap: doc va ghep cac tep Instacart trong data/raw thanh mot bang."""
        bang = BoNap(self._cau_hinh.duong_dan("raw")).nap()
        so_dong_goc = len(bang)
        bang = self._lay_mau(bang)
        dich = self._tep("interim", "da_nap")
        dich.parent.mkdir(parents=True, exist_ok=True)
        bang.to_csv(dich, index=False, encoding="utf-8")
        NHAT_KY.info(
            "Nap xong: %d dong vao, %d dong ra, %d dong bi loai, %d cot",
            so_dong_goc,
            len(bang),
            so_dong_goc - len(bang),
            bang.shape[1],
        )

    def lam_sach(self) -> None:
        """Giai doan lam sach: ghi bang sach vao data/processed va thong ke vao data/interim."""
        truoc = self._doc(self._tep("interim", "da_nap"))
        sau = LamSach().lam_sach(truoc)
        thong_ke = ThongKeLamSach().dem(truoc, sau)
        dich = self._tep("processed", "tep_sach")
        dich.parent.mkdir(parents=True, exist_ok=True)
        sau.to_csv(dich, index=False, encoding="utf-8")
        so_lieu = {
            "so_dong_tho": len(truoc),
            "so_dong_sach": len(sau),
            "thong_ke_lam_sach": thong_ke,
        }
        _ghi_json(self._tep("interim", "thong_ke"), so_lieu)
        NHAT_KY.info(
            "Lam sach xong: %d dong vao, %d dong ra, %d dong bi loai; %s",
            len(truoc),
            len(sau),
            len(truoc) - len(sau),
            thong_ke,
        )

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
            sach, self._cau_hinh.duong_dan("hinh")
        )
        tep_thong_ke = self._tep("interim", "thong_ke")
        tep_ket_qua = self._tep("interim", "ket_qua")
        for tep in (tep_thong_ke, tep_ket_qua):
            if not tep.is_file():
                raise ThieuTepError(f"Chua co {tep}; hay chay giai doan truoc do")
        thong_ke = json.loads(tep_thong_ke.read_text(encoding="utf-8"))
        ket_qua = json.loads(tep_ket_qua.read_text(encoding="utf-8"))
        bang = sorted(self._cau_hinh.duong_dan("bang").glob("*.csv"))
        tom_tat = TomTat(self._cau_hinh)
        noi_dung = tom_tat.lap({
            **thong_ke,
            "ket_qua": ket_qua,
            "hinh": [self._duong_dan_tuong_doi(p) for p in hinh],
            "bang": [self._duong_dan_tuong_doi(p) for p in bang],
            "phien_ban_python": platform.python_version(),
            "thoi_gian_chay_giay": round(self.thoi_gian_chay(), 1),
        })
        tom_tat.ghi(noi_dung, self._cau_hinh.duong_dan("tom_tat"))
        NHAT_KY.info("Bieu do xong: %d hinh", len(hinh))

    def chay(self, giai_doan: str) -> None:
        """Chay mot giai doan hoac tat ca, in dong [xong] sau moi giai doan."""
        cac_buoc = {
            "nap": self.nap,
            "lam-sach": self.lam_sach,
            "phan-tich": self.phan_tich,
            "bieu-do": self.bieu_do,
        }
        for ten in GIAI_DOAN if giai_doan == "tat-ca" else [giai_doan]:
            NHAT_KY.info("Bat dau giai doan %s luc %s", ten, TomTat.thoi_diem())
            cac_buoc[ten]()
            print(f"[xong] {ten}")


def chay_nap(cau_hinh: CauHinh) -> None:
    """Chay giai doan nap (doc, ghep, lay mau) rieng le."""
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
        description="Phan tich hanh vi mua sam va xu huong mua lai tren Instacart"
    )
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
        logging.basicConfig(
            filename=tep_nhat_ky,
            filemode=che_do,
            encoding="utf-8",
            level=logging.INFO,
            format="%(asctime)s %(name)s %(levelname)s %(message)s",
        )
        DieuPhoi(cau_hinh).chay(tham_so.giai_doan)
    except (LoiDuAn, OSError, ValueError, KeyError, pd.errors.MergeError) as loi:
        NHAT_KY.error("Loi: %s: %s", type(loi).__name__, loi)
        print(f"Loi: {type(loi).__name__}: {loi}", file=sys.stderr)
        return 1
    except Exception as loi:  # pragma: no cover - chan truy vet ra man hinh
        NHAT_KY.exception("Loi khong mong doi")
        print(f"Loi: {type(loi).__name__}: {loi}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
