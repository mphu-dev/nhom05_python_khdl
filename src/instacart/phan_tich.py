"""Lop va ham tong hop nhu cau mua sam, tra loi cau hoi phan tich va lap tep tom tat."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import DuLieuRongError, KiemTraBang, ThieuCotError

NHAT_KY = logging.getLogger("instacart.phan_tich")


class PhanTich:
    """Tong hop nhu cau mua sam theo gio, thu trong tuan, nganh hang va tra loi cau hoi."""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Tao doi tuong phan tich tu cau hinh du an."""
        self._cau_hinh = cau_hinh
        self._cot = cau_hinh["cot"]
        self._mien = cau_hinh["lam_sach"]["mien_gia_tri"]
        self._tham_so = cau_hinh["phan_tich"]
        self._cac_ngay = list(range(
            self._mien["thu_trong_tuan"][0],
            self._mien["thu_trong_tuan"][1] + 1,
        ))
        self._cac_gio = list(range(
            self._mien["gio_dat"][0],
            self._mien["gio_dat"][1] + 1,
        ))

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tong hop nhu cau theo cac cot nhom (moi dong la mot san pham trong mot don)."""
        cot = self._cot
        if not theo:
            raise ThieuCotError("Can it nhat mot cot de nhom (tham so `theo` dang rong)")
        can_co = list(theo) + [cot["ma_don"], cot["mua_lai"]]
        KiemTraBang.yeu_cau_cot(df, can_co + [cot["so_ngay_tu_lan_truoc"]])
        KiemTraBang.yeu_cau_du_lieu(df, can_co)
        ket_qua = df.groupby(list(theo), observed=True).agg(
            so_dong=(cot["ma_don"], "size"),
            so_don=(cot["ma_don"], "nunique"),
            ty_le_mua_lai=(cot["mua_lai"], "mean"),
            chu_ky_mua_lai_trung_vi=(cot["so_ngay_tu_lan_truoc"], "median"),
        )
        ket_qua["so_sp_tren_don"] = ket_qua["so_dong"] / ket_qua["so_don"]
        return ket_qua.reset_index()

    def ma_tran_nhu_cau(self, df: pd.DataFrame) -> pd.DataFrame:
        """Dem so san pham ban ra theo tung o (thu trong tuan, gio dat hang). """
        cot = [self._cot["thu_trong_tuan"], self._cot["gio_dat"]]
        KiemTraBang.yeu_cau_du_lieu(df, cot)
        self._kiem_tra_mien(df, "thu_trong_tuan")
        self._kiem_tra_mien(df, "gio_dat")
        dem = df.groupby(cot, observed=True).size().unstack(fill_value=0)
        return dem.reindex(
            index=self._cac_ngay,
            columns=self._cac_gio,
            fill_value=0,
        ).astype("int64")

    def bang_nhom_hang(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lap bang chi so cho tung nganh hang: san luong, tinh on dinh va mua lai."""
        nhom, ngay = self._cot["nganh_hang"], self._cot["thu_trong_tuan"]
        bang = self.tong_hop(df, [nhom]).set_index(nhom)
        KiemTraBang.yeu_cau_du_lieu(df, [ngay])
        self._kiem_tra_mien(df, "thu_trong_tuan")
        bi_bo = int(df[nhom].isna().sum())
        if bi_bo:
            NHAT_KY.info("Bo %d dong khong co nganh hang khoi bang nganh hang", bi_bo)
        theo_ngay = (
            df.groupby([nhom, ngay], observed=True)
            .size()
            .unstack(fill_value=0)
            .reindex(columns=self._cac_ngay, fill_value=0)
        )
        bang["ty_trong"] = bang["so_dong"] / bang["so_dong"].sum()
        trung_binh = theo_ngay.mean(axis=1).replace(0, np.nan)
        bang["he_so_bien_thien"] = theo_ngay.std(axis=1, ddof=0) / trung_binh
        return bang.reset_index()

    def tra_loi(self, df: pd.DataFrame) -> dict[str, object]:
        """Tra loi cau hoi: nhu cau tap trung khi nao, nganh nao bien dong, mua lai cao nhat."""
        cot = self._cot
        ma_tran = self.ma_tran_nhu_cau(df)
        bang = self.bang_nhom_hang(df)
        du_dong = bang[bang["so_dong"] >= self._tham_so["so_luot_mua_toi_thieu"]]
        if du_dong.empty:
            raise DuLieuRongError(
                "Khong nganh hang nao du so luot mua toi thieu de xep hang"
            )
        gia_tri = ma_tran.to_numpy()
        vi_tri_ngay, vi_tri_gio = np.unravel_index(gia_tri.argmax(), gia_tri.shape)
        hang = {
            ten: du_dong.loc[du_dong[chi_so].agg(ham)]
            for ten, chi_so, ham in (
                ("bien_dong", "he_so_bien_thien", "idxmax"),
                ("on_dinh", "he_so_bien_thien", "idxmin"),
                ("lai_cao", "ty_le_mua_lai", "idxmax"),
                ("lai_thap", "ty_le_mua_lai", "idxmin"),
            )
        }
        nhom = cot["nganh_hang"]
        return {
            "so_dong": int(gia_tri.sum()),
            "so_don": int(df[cot["ma_don"]].nunique()),
            "ngay_cao_diem": int(ma_tran.index[vi_tri_ngay]),
            "gio_cao_diem": int(ma_tran.columns[vi_tri_gio]),
            "so_dong_khung_cao_diem": int(gia_tri.max()),
            "ty_so_dinh_tren_trung_binh": round(float(gia_tri.max() / gia_tri.mean()), 2),
            "nhom_bien_dong_nhat": str(hang["bien_dong"][nhom]),
            "he_so_bien_thien_cao_nhat": round(
                float(hang["bien_dong"]["he_so_bien_thien"]), 4
            ),
            "nhom_on_dinh_nhat": str(hang["on_dinh"][nhom]),
            "he_so_bien_thien_thap_nhat": round(
                float(hang["on_dinh"]["he_so_bien_thien"]), 4
            ),
            "nhom_mua_lai_cao_nhat": str(hang["lai_cao"][nhom]),
            "ty_le_mua_lai_cao_nhat": round(float(hang["lai_cao"]["ty_le_mua_lai"]), 4),
            "nhom_mua_lai_thap_nhat": str(hang["lai_thap"][nhom]),
            "ty_le_mua_lai_thap_nhat": round(float(hang["lai_thap"]["ty_le_mua_lai"]), 4),
            "ty_le_mua_lai_chung": round(float(df[cot["mua_lai"]].mean()), 4),
            "so_nhom_xep_hang": int(len(du_dong)),
        }

    def _kiem_tra_mien(self, df: pd.DataFrame, khoa: str) -> None:
        """Kiem tra mot cot (goi theo khoa logic) nam trong mien khai bao o cau hinh."""
        thap, cao = self._mien[khoa]
        KiemTraBang.yeu_cau_mien(df, self._cot[khoa], thap, cao)


class TomTat:
    """Lap va ghi ket_qua/tom_tat.json tu cac so lieu trung gian."""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Tao doi tuong lap tom tat tu cau hinh du an."""
        self._cau_hinh = cau_hinh

    def lap(self, so_lieu: dict[str, object]) -> dict[str, object]:
        """Ghep so lieu chay voi thong tin nhom thanh tu dien dung khuon tom_tat.json."""
        cau_hinh = self._cau_hinh
        thu_muc_raw = cau_hinh["duong_dan"]["raw"]
        nguon_cau_hinh = cau_hinh["nguon"]
        if isinstance(nguon_cau_hinh, dict):
            nguon = [
                {
                    "ten": ten,
                    "loai": Path(tep).suffix.lstrip(".").lower() or "csv",
                    "duong_dan": f"{thu_muc_raw}/{tep}",
                }
                for ten, tep in nguon_cau_hinh.items()
            ]
        else:
            nguon = [
                {
                    "ten": m["ten"],
                    "loai": m["loai"],
                    "duong_dan": f"{thu_muc_raw}/{m['tep']}",
                }
                for m in nguon_cau_hinh
            ]
        return {
            "nhom": cau_hinh["nhom"],
            "thanh_vien": cau_hinh["thanh_vien"],
            "cau_hoi": cau_hinh["cau_hoi"],
            "nguon_du_lieu": nguon,
            **so_lieu,
            "seed": cau_hinh.seed,
        }

    def ghi(self, tom_tat: dict[str, object], dich: Path) -> Path:
        """Ghi tom tat ra tep JSON ma hoa UTF-8."""
        dich.parent.mkdir(parents=True, exist_ok=True)
        dich.write_text(
            json.dumps(tom_tat, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return dich

    @staticmethod
    def thoi_diem() -> str:
        """Thoi diem hien tai dang ISO, dung de dong dau nhat ky."""
        return datetime.now().isoformat(timespec="seconds")


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh."""
    return PhanTich(CauHinh.tu_tep()).tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi phan tich bang cac con so cu the."""
    return PhanTich(CauHinh.tu_tep()).tra_loi(df)
