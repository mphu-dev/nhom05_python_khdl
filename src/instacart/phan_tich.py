"""Lop va ham tong hop so lieu, tra loi cau hoi phan tich va lap tep tom tat."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import DuLieuRongError, KiemTraBang


class PhanTich:
    """Tong hop gia thue theo nhom va tra loi cau hoi xep hang giua cac quan."""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Tao bo phan tich.

        Tham so:
            cau_hinh: cau hinh cua du an.

        Tra ve:
            Khong co.

        Ngoai le:
            Khong co.
        """
        self._cau_hinh = cau_hinh
        self._cot = cau_hinh["cot"]
        self._tham_so = cau_hinh["phan_tich"]

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tong hop gia va dien tich theo cac cot nhom.

        Tham so:
            df: bang du lieu da lam sach.
            theo: danh sach ten cot dung de nhom.

        Tra ve:
            Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

        Ngoai le:
            ThieuCotError: khi mot ten cot khong co trong df.
        """
        gia, dien_tich = self._cot["gia"], self._cot["dien_tich"]
        KiemTraBang.yeu_cau_cot(df, list(theo) + [gia, dien_tich])
        nhom = df.groupby(list(theo), observed=True)
        ket_qua = nhom.agg(so_tin=(gia, "size"), gia_trung_vi=(gia, "median"),
                           gia_trung_binh=(gia, "mean"), gia_p25=(gia, lambda s: s.quantile(0.25)),
                           gia_p75=(gia, lambda s: s.quantile(0.75)),
                           dien_tich_trung_vi=(dien_tich, "median"))
        ket_qua["gia_m2_trung_vi"] = nhom.apply(
            lambda g: (g[gia] / g[dien_tich]).median(), include_groups=False)
        cot_dan_so = self._cot["dan_so"]
        if self._cot["quan"] in theo and cot_dan_so in df.columns:
            ket_qua[cot_dan_so] = nhom[cot_dan_so].first()
            ket_qua["tin_tren_10000_dan"] = ket_qua["so_tin"] / ket_qua[cot_dan_so] * 10000
        return ket_qua.reset_index()

    def tra_loi(self, df: pd.DataFrame) -> dict[str, object]:
        """Tra loi cau hoi: gia trung vi cua loai can ho da chon chenh nhau bao nhieu giua cac quan.

        Tham so:
            df: bang du lieu da lam sach.

        Tra ve:
            Tu dien cac con so tra loi: quan cao nhat, thap nhat, gia trung vi, ty so, so quan.

        Ngoai le:
            ThieuCotError: khi thieu cot can thiet.
            DuLieuRongError: khi khong quan nao du so tin toi thieu.
        """
        quan, phong = self._cot["quan"], self._cot["phong_ngu"]
        KiemTraBang.yeu_cau_cot(df, [quan, phong, self._cot["gia"], self._cot["dien_tich"]])
        loai = df[df[phong] == self._tham_so["so_phong_ngu"]]
        bang = self.tong_hop(loai, [quan]) if len(loai) else loai
        bang = bang[bang["so_tin"] >= self._tham_so["so_tin_toi_thieu"]] if len(bang) else bang
        if bang.empty:
            raise DuLieuRongError("Khong quan nao du so tin toi thieu de xep hang")
        cao = bang.loc[bang["gia_trung_vi"].idxmax()]
        thap = bang.loc[bang["gia_trung_vi"].idxmin()]
        gia_cao, gia_thap = float(cao["gia_trung_vi"]), float(thap["gia_trung_vi"])
        return {"quan_cao_nhat": str(cao[quan]), "gia_trung_vi_cao_nhat": gia_cao,
                "quan_thap_nhat": str(thap[quan]), "gia_trung_vi_thap_nhat": gia_thap,
                "ty_so_cao_tren_thap": round(gia_cao / gia_thap, 2),
                "so_quan_xep_hang": int(len(bang)),
                "gia_trung_vi_chung": float(loai[self._cot["gia"]].median())}


class TomTat:
    """Lap va ghi ket_qua/tom_tat.json tu cac so lieu trung gian."""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Tao bo lap tom tat.

        Tham so:
            cau_hinh: cau hinh cua du an.

        Tra ve:
            Khong co.

        Ngoai le:
            Khong co.
        """
        self._cau_hinh = cau_hinh

    def lap(self, so_lieu: dict[str, object]) -> dict[str, object]:
        """Ghep so lieu chay voi thong tin nhom thanh tu dien dung khuon tom_tat.json.

        Tham so:
            so_lieu: cac khoa so_dong_tho, so_dong_sach, thong_ke_lam_sach, ket_qua, hinh,
                bang, phien_ban_python, thoi_gian_chay_giay.

        Tra ve:
            Tu dien tom tat day du.

        Ngoai le:
            Khong co.
        """
        cau_hinh = self._cau_hinh
        nguon = [{"ten": m["ten"], "loai": m["loai"],
                  "duong_dan": f"{cau_hinh['duong_dan']['raw']}/{m['tep']}"}
                 for m in cau_hinh["nguon"]]
        return {"nhom": cau_hinh["nhom"], "thanh_vien": cau_hinh["thanh_vien"],
                "cau_hoi": cau_hinh["cau_hoi"], "nguon_du_lieu": nguon, **so_lieu,
                "seed": cau_hinh.seed}

    def ghi(self, tom_tat: dict[str, object], dich: Path) -> Path:
        """Ghi tom tat ra tep JSON ma hoa UTF-8.

        Tham so:
            tom_tat: tu dien tom tat.
            dich: duong dan tep dich.

        Tra ve:
            Duong dan tep da ghi.

        Ngoai le:
            Khong co.
        """
        dich.parent.mkdir(parents=True, exist_ok=True)
        dich.write_text(json.dumps(tom_tat, ensure_ascii=False, indent=2), encoding="utf-8")
        return dich

    @staticmethod
    def thoi_diem() -> str:
        """Thoi diem hien tai dang ISO, dung de dong dau nhat ky."""
        return datetime.now().isoformat(timespec="seconds")


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

    Ngoai le:
        ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
    """
    return PhanTich(CauHinh.tu_tep()).tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi phan tich bang cac con so cu the.

    Tham so:
        df: bang du lieu da lam sach.

    Tra ve:
        Tu dien cac con so tra loi.

    Ngoai le:
        ThieuCotError: khi thieu cot can thiet.
        DuLieuRongError: khi khong quan nao du so tin toi thieu.
    """
    return PhanTich(CauHinh.tu_tep()).tra_loi(df)
