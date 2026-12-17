"""Doc cau_hinh.yaml va kiem tra gia tri."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .lop_co_so import CauHinhError, ThieuTepError

GOC_KHO = Path(__file__).resolve().parents[2]
KHOA_BAT_BUOC = ["seed", "nhom", "thanh_vien", "cau_hoi", "duong_dan", "nguon", "tep_trung_gian",
                 "tep_sach", "cot", "lam_sach", "bang_tong_hop", "phan_tich", "bieu_do"]


class CauHinh:
    """Giu cac gia tri trong cau_hinh.yaml va doi duong dan tuong doi ra tuyet doi luc chay."""

    def __init__(self, du_lieu: dict[str, Any], goc: Path) -> None:
        """Tao doi tuong cau hinh tu mot tu dien da doc.

        Tham so:
            du_lieu: noi dung tep yaml.
            goc: thu muc goc cua kho, dung de giai duong dan tuong doi.

        Tra ve:
            Khong co.

        Ngoai le:
            CauHinhError: khi thieu khoa bat buoc.
        """
        thieu = [k for k in KHOA_BAT_BUOC if k not in du_lieu]
        if thieu:
            raise CauHinhError(f"cau_hinh.yaml thieu khoa: {', '.join(thieu)}")
        self._du_lieu = du_lieu
        self._goc = Path(goc)

    @classmethod
    def tu_tep(cls, duong_dan: str | Path | None = None) -> "CauHinh":
        """Doc cau hinh tu tep yaml.

        Tham so:
            duong_dan: tep yaml; mac dinh la cau_hinh.yaml o thu muc goc kho.

        Tra ve:
            Doi tuong CauHinh.

        Ngoai le:
            ThieuTepError: khi khong co tep.
            CauHinhError: khi yaml hong hoac thieu khoa.
        """
        tep = Path(duong_dan) if duong_dan else GOC_KHO / "cau_hinh.yaml"
        if not tep.is_file():
            raise ThieuTepError(f"Khong tim thay tep cau hinh: {tep}")
        try:
            du_lieu = yaml.safe_load(tep.read_text(encoding="utf-8"))
        except yaml.YAMLError as loi:
            raise CauHinhError(f"Tep cau hinh khong doc duoc: {tep}") from loi
        return cls(du_lieu, tep.resolve().parent)

    @property
    def goc(self) -> Path:
        """Thu muc goc cua kho ma."""
        return self._goc

    @property
    def seed(self) -> int:
        """Hat giong cho moi yeu to ngau nhien."""
        return int(self._du_lieu["seed"])

    def duong_dan(self, ten: str) -> Path:
        """Doi mot duong dan trong cau hinh thanh duong dan day du.

        Tham so:
            ten: khoa trong muc duong_dan cua cau hinh.

        Tra ve:
            Duong dan tinh tu thu muc goc kho.

        Ngoai le:
            CauHinhError: khi khoa khong co.
        """
        try:
            return self._goc / self._du_lieu["duong_dan"][ten]
        except KeyError as loi:
            raise CauHinhError(f"Khong co duong_dan.{ten} trong cau hinh") from loi

    def __getitem__(self, khoa: str) -> Any:
        """Lay gia tri cap ngoai cung theo khoa."""
        return self._du_lieu[khoa]

    def __repr__(self) -> str:
        """Chuoi mo ta ngan gon."""
        return f"CauHinh(goc={self._goc.name!r}, seed={self.seed})"