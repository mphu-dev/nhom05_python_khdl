
"""Lop va ham nap du lieu Instacart:
moi tep CSV mot nguon, BoNap doc va hop nhat cac nguon."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd


NHAT_KY = logging.getLogger("instacart.nap")


class ThieuTepError(FileNotFoundError):
    """Loi khi tep du lieu khong ton tai."""


class ThieuCotError(ValueError):
    """Loi khi bang du lieu thieu cot khoa de ghep."""


class NguonDuLieu:
    """Lop co so cho cac nguon du lieu."""

    def __init__(self, ten: str, duong_dan: str | Path) -> None:
        self.ten = ten
        self.duong_dan = Path(duong_dan)

    def kiem_tra_ton_tai(self) -> None:
        """Kiem tra tep du lieu co ton tai hay khong."""
        if not self.duong_dan.is_file():
            raise ThieuTepError(
                f"Khong tim thay tep du lieu: {self.duong_dan}"
            )

    def doc(self) -> pd.DataFrame:
        """Doc tep du lieu."""
        raise NotImplementedError

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.ten!r})"


class NguonCsv(NguonDuLieu):
    """Doc mot tep CSV thanh bang du lieu."""

    def doc(self) -> pd.DataFrame:
        """Doc tep CSV.

        Tra ve:
            Bang du lieu doc tu tep CSV.

        Ngoai le:
            ThieuTepError: khi tep khong ton tai.
        """
        self.kiem_tra_ton_tai()

        bang = pd.read_csv(self.duong_dan)

        NHAT_KY.info(
            "Doc %s: %d dong, %d cot",
            self.ten,
            len(bang),
            len(bang.columns),
        )

        return bang


class NguonSanPhamTrongDon(NguonCsv):
    """Doc bang san pham trong don hang tu tep prior."""

    def doc(self) -> pd.DataFrame:
        """Doc bang order_products__prior.csv."""
        return super().doc()


class BoNap:
    """Quan ly cac nguon va hop nhat thanh mot bang Instacart."""

    TEN_TEP = {
        "orders": "orders.csv",
        "order_products": "order_products__prior.csv",
        "products": "products.csv",
        "aisles": "aisles.csv",
        "departments": "departments.csv",
    }

    def __init__(
        self,
        thu_muc: str | Path,
    ) -> None:
        """Tao bo nap du lieu.

        Tham so:
            thu_muc: thu muc chua 5 tep CSV Instacart.
        """
        self._thu_muc = Path(thu_muc)

        self._nguon = {
            ten: (
                NguonSanPhamTrongDon(ten, self._thu_muc / tep)
                if ten == "order_products"
                else NguonCsv(ten, self._thu_muc / tep)
            )
            for ten, tep in self.TEN_TEP.items()
        }

    def nap(self) -> pd.DataFrame:
        """Doc 5 nguon va ghep thanh bang du lieu chung.

        Tra ve:
            Bang du lieu Instacart da hop nhat.

        Ngoai le:
            ThieuTepError: khi tep nguon khong ton tai.
            ThieuCotError: khi thieu cot khoa de ghep.
        """

        orders = self._nguon["orders"].doc()
        san_pham_don = self._nguon["order_products"].doc()
        products = self._nguon["products"].doc()
        aisles = self._nguon["aisles"].doc()
        departments = self._nguon["departments"].doc()

        bang = self._ghep(
            orders,
            san_pham_don,
            "order_id",
        )

        bang = self._ghep(
            bang,
            products,
            "product_id",
        )

        bang = self._ghep(
            bang,
            aisles,
            "aisle_id",
        )

        bang = self._ghep(
            bang,
            departments,
            "department_id",
        )

        NHAT_KY.info(
            "Hoan tat nap du lieu: %d dong, %d cot",
            len(bang),
            len(bang.columns),
        )

        return bang

    @staticmethod
    def _ghep(
        chinh: pd.DataFrame,
        phu: pd.DataFrame,
        cot_khoa: str,
    ) -> pd.DataFrame:
        """Ghep hai bang theo khoa, giu cac dong cua bang chinh."""

        for bang in (chinh, phu):
            if cot_khoa not in bang.columns:
                raise ThieuCotError(
                    f"Khong tim thay cot khoa '{cot_khoa}'"
                )

        ket_qua = chinh.merge(
            phu,
            on=cot_khoa,
            how="left",
            validate="many_to_one",
        )

        NHAT_KY.info(
            "Ghep theo %s: %d dong",
            cot_khoa,
            len(ket_qua),
        )

        return ket_qua

    def __len__(self) -> int:
        """Tra ve so nguon CSV duoc quan ly."""
        return len(self._nguon)


def nap_du_lieu(
    duong_dan: str | Path,
) -> pd.DataFrame:
    """Nap va hop nhat 5 tep CSV Instacart.

    Tham so:
        duong_dan: thu muc chua cac tep CSV.

    Tra ve:
        Bang du lieu Instacart da hop nhat.

    Ngoai le:
        ThieuTepError: khi tep nguon khong ton tai.
        ThieuCotError: khi thieu cot khoa de ghep.
    """

    return BoNap(duong_dan).nap()
