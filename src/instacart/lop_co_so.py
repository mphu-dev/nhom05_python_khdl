"""Lop truu tuong va cac lop dung chung: ngoai le, kiem tra bang, chuan hoa ten, nguon du lieu."""

from __future__ import annotations

import re
import unicodedata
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
    """Bang khong co dong nao de xu ly."""


class CotToanThieuError(LoiDuAn):
    """Mot cot bat buoc chi gom gia tri thieu."""


class KiemTraBang:
    """Kiem tra mot bang du lieu co du dieu kien de xu ly hay chua."""

    @staticmethod
    def yeu_cau_cot(df: pd.DataFrame, cot: list[str]) -> None:
        """Bao dam bang co du cac cot bat buoc.

        Tham so:
            df: bang can kiem tra.
            cot: danh sach ten cot bat buoc.

        Tra ve:
            Khong co.

        Ngoai le:
            ThieuCotError: khi co it nhat mot cot khong nam trong df.
        """
        thieu = [c for c in cot if c not in df.columns]
        if thieu:
            raise ThieuCotError(f"Bang thieu cot bat buoc: {', '.join(thieu)}")

    @classmethod
    def yeu_cau_du_lieu(cls, df: pd.DataFrame, cot: list[str]) -> None:
        """Bao dam bang co cot, co dong, va khong cot nao toan gia tri thieu.

        Tham so:
            df: bang can kiem tra.
            cot: danh sach ten cot bat buoc.

        Tra ve:
            Khong co.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            DuLieuRongError: khi bang khong co dong nao.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        """
        cls.yeu_cau_cot(df, cot)
        if len(df) == 0:
            raise DuLieuRongError("Bang khong co dong nao")
        for ten in cot:
            if df[ten].isna().all():
                raise CotToanThieuError(f"Cot '{ten}' toan gia tri thieu")


class ChuanHoaTen:
    """Dua ten don vi hanh chinh ve mot khoa so sanh duoc."""

    @staticmethod
    def tao_khoa(ten: object) -> str:
        """Tao khoa so sanh tu ten viet tu do ('Q.1', 'quan 1', 'Quan 1' cung khoa).

        Tham so:
            ten: ten goc, co the thieu hoac khong phai chuoi.

        Tra ve:
            Khoa chu thuong khong dau; chuoi rong neu ten bi thieu.

        Ngoai le:
            Khong co.
        """
        if pd.isna(ten):
            return ""
        van_ban = str(ten).replace("\u0111", "d").replace("\u0110", "D")
        van_ban = unicodedata.normalize("NFKD", van_ban)
        van_ban = "".join(c for c in van_ban if not unicodedata.combining(c)).lower()
        van_ban = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", van_ban)).strip()
        so_quan = re.fullmatch(r"(?:quan|q)\s*(\d+)", van_ban)
        if so_quan:
            return f"quan {so_quan.group(1)}"
        return re.sub(r"^(?:quan|q|huyen|h|tp|thanh pho)\s+", "", van_ban)


class NguonDuLieu(ABC):
    """Giao dien chung cua moi nguon du lieu: biet doc minh thanh mot bang."""

    def __init__(self, ten: str, duong_dan: Path) -> None:
        """Tao nguon du lieu.

        Tham so:
            ten: ten goi de ghi nhat ky.
            duong_dan: tep chua du lieu.

        Tra ve:
            Khong co.

        Ngoai le:
            Khong co.
        """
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
        """Bao dam tep cua nguon ton tai.

        Tham so:
            Khong co.

        Tra ve:
            Khong co.

        Ngoai le:
            ThieuTepError: khi tep khong ton tai.
        """
        if not self._duong_dan.is_file():
            raise ThieuTepError(f"Khong tim thay tep: {self._duong_dan}")

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Doc toan bo nguon thanh mot bang.

        Tham so:
            Khong co.

        Tra ve:
            Bang du lieu goc, chua lam sach.

        Ngoai le:
            ThieuTepError: khi tep khong ton tai.
        """

    def __repr__(self) -> str:
        """Chuoi mo ta ngan gon dung cho nhat ky."""
        return f"{type(self).__name__}(ten={self._ten!r}, tep={self._duong_dan.name!r})"
