"""Lop truu tuong va cac lop dung chung: ngoai le, kiem tra bang, nguon du lieu."""

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDuAn(Exception):
    """Lop goc cua moi ngoai le do chuong trinh chu dong phat ra."""


class CauHinhError(LoiDuAn):
    """Tep cau hinh thieu hoac sai gia tri."""


class ThieuTepError(LoiDuAn):
    """Khong tim thay mot tep dau vao can thiet."""


class ThieuCotError(LoiDuAn):
    """Bang khong co mot cot bat buoc."""


class DuLieuRongError(LoiDuAn):
    """Bang khong co dong nao de xu ly, hoac khong nhom nao du dieu kien."""


class CotToanThieuError(LoiDuAn):
    """Mot cot bat buoc chi gom gia tri thieu."""


class MienGiaTriError(LoiDuAn):
    """Mot cot co gia tri nam ngoai mien cho phep (vi du gio ngoai 0-23)."""


class KiemTraBang:
    """Kiem tra mot bang du lieu co du dieu kien de xu ly hay chua."""

    @staticmethod
    def yeu_cau_cot(df: pd.DataFrame, cot: list[str]) -> None:
        """Bao dam bang co du cac cot bat buoc."""
        thieu = [c for c in cot if c not in df.columns]
        if thieu:
            raise ThieuCotError(f"Bang thieu cot bat buoc: {', '.join(thieu)}")

    @classmethod
    def yeu_cau_du_lieu(cls, df: pd.DataFrame, cot: list[str]) -> None:
        """Bao dam bang co cot, co dong, va khong cot nao toan gia tri thieu."""
        cls.yeu_cau_cot(df, cot)
        if len(df) == 0:
            raise DuLieuRongError("Bang khong co dong nao")
        for ten in cot:
            if df[ten].isna().all():
                raise CotToanThieuError(f"Cot '{ten}' toan gia tri thieu")

    @staticmethod
    def yeu_cau_mien(df: pd.DataFrame, cot: str, thap: float, cao: float) -> None:
        """Bao dam moi gia tri co mat cua mot cot nam trong khoang [thap, cao]."""
        gia_tri = df[cot].dropna()
        ngoai = int(((gia_tri < thap) | (gia_tri > cao)).sum())
        if ngoai:
            raise MienGiaTriError(
                f"Cot '{cot}' co {ngoai} gia tri ngoai mien [{thap}, {cao}]")


class NguonDuLieu(ABC):
    """Giao dien chung cua moi nguon du lieu: biet doc minh thanh mot bang."""

    def __init__(self, ten: str, duong_dan: Path) -> None:
        self._ten = ten
        self._duong_dan = Path(duong_dan)

    @property
    def ten(self) -> str:
        """Ten goi cua nguon."""
        return self._ten

    @property
    def duong_dan(self) -> Path:
        """Duong dan toi tep cua nguon."""
        return self._duong_dan

    def kiem_tra_ton_tai(self) -> None:
        """Bao dam tep cua nguon ton tai."""
        if not self._duong_dan.is_file():
            raise ThieuTepError(f"Khong tim thay tep: {self._duong_dan}")

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Doc toan bo nguon thanh mot bang."""

    def __repr__(self) -> str:
        """Chuoi mo ta ngan gon dung cho nhat ky."""
        return f"{type(self).__name__}(ten={self._ten!r}, tep={self._duong_dan.name!r})"
