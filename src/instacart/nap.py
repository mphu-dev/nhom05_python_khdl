"""Lop va ham nap du lieu Instacart:
moi tep CSV mot nguon, BoNap doc va hop nhat cac nguon."""

import logging
from pathlib import Path

import pandas as pd

from .lop_co_so import NguonDuLieu, ThieuCotError, ThieuTepError

NHAT_KY = logging.getLogger("instacart.nap")


class NguonCsv(NguonDuLieu):
    """Doc mot tep CSV thanh bang du lieu."""

    def doc(self) -> pd.DataFrame:
        """Doc tep CSV.

        Tham so:
            Khong co.

        Tra ve:
            Bang du lieu doc tu tep CSV.

        Ngoai le:
            ThieuTepError: khi tep khong ton tai hoac khong doc duoc.
        """
        self.kiem_tra_ton_tai()
        try:
            bang = pd.read_csv(self.duong_dan)
        except (OSError, pd.errors.ParserError, pd.errors.EmptyDataError) as loi:
            raise ThieuTepError(
                f"Khong doc duoc tep CSV '{self.duong_dan}': {loi}"
            ) from loi

        NHAT_KY.info(
            "Doc %s (%s): %d dong, %d cot",
            self.ten,
            self.duong_dan.name,
            len(bang),
            len(bang.columns),
        )
        return bang


class NguonSanPhamTrongDon(NguonCsv):
    """Doc bang san pham trong don hang tu tep prior."""

    def doc(self) -> pd.DataFrame:
        """Doc bang order_products__prior.csv.

        Tham so:
            Khong co.

        Tra ve:
            Bang chi tiet san pham trong don hang.

        Ngoai le:
            ThieuTepError: khi tep khong ton tai hoac khong doc duoc.
        """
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

    def __init__(self, thu_muc: str | Path) -> None:
        """Tao bo nap du lieu.

        Tham so:
            thu_muc: thu muc chua 5 tep CSV Instacart.

        Tra ve:
            Khong co.
        """
        self._thu_muc = Path(thu_muc)
        self._nguon: dict[str, NguonDuLieu] = {
            ten: (
                NguonSanPhamTrongDon(ten, self._thu_muc / tep)
                if ten == "order_products"
                else NguonCsv(ten, self._thu_muc / tep)
            )
            for ten, tep in self.TEN_TEP.items()
        }

    def nap(self) -> pd.DataFrame:
        """Doc 5 nguon va ghep thanh bang du lieu chung.

        Tham so:
            Khong co.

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

        # Mot don hang co nhieu san pham -> quan he one_to_many
        bang = self._ghep(orders, san_pham_don, "order_id", "one_to_many")
        bang = self._ghep(bang, products, "product_id", "many_to_one")
        bang = self._ghep(bang, aisles, "aisle_id", "many_to_one")
        bang = self._ghep(bang, departments, "department_id", "many_to_one")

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
        kieu_quan_he: str = "many_to_one",
    ) -> pd.DataFrame:
        """Ghep hai bang theo khoa, giu cac dong cua bang chinh."""
        for bang in (chinh, phu):
            if cot_khoa not in bang.columns:
                raise ThieuCotError(f"Khong tim thay cot khoa '{cot_khoa}'")

        ket_qua = chinh.merge(
            phu,
            on=cot_khoa,
            how="left",
            validate=kieu_quan_he,
        )
        NHAT_KY.info("Ghep theo %s (%s): %d dong", cot_khoa, kieu_quan_he, len(ket_qua))
        return ket_qua

    def __len__(self) -> int:
        """Tra ve so nguon CSV duoc quan ly."""
        return len(self._nguon)

    def __repr__(self) -> str:
        """Chuoi mo ta ngan gon BoNap."""
        return f"BoNap(thu_muc={self._thu_muc.name!r}, so_nguon={len(self)})"


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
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
