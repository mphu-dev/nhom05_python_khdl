"""Lop va ham nap du lieu Instacart:
moi tep CSV mot nguon, BoNap doc va hop nhat cac nguon."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd


NHAT_KY = logging.getLogger("instacart.nap")


# Ten cac tep du lieu, thong nhat voi config.yaml.
TEN_TEP = {
    "don_hang": "orders.csv",
    "chi_tiet_don_truoc": "order_products__prior.csv",
    "san_pham": "products.csv",
    "ke_hang": "aisles.csv",
    "nganh_hang": "departments.csv",
}


class ThieuTepError(FileNotFoundError):
    """Loi khi khong tim thay tep du lieu."""


class ThieuCotError(ValueError):
    """Loi khi bang du lieu thieu cot bat buoc."""


class NguonDuLieu:
    """Lop co so dai dien cho mot nguon du lieu."""

    def __init__(self, duong_dan: Path):
        self.duong_dan = Path(duong_dan)

    def kiem_tra_ton_tai(self) -> None:
        """Kiem tra tep du lieu co ton tai hay khong."""

        if not self.duong_dan.exists():
            raise ThieuTepError(
                f"Khong tim thay tep: {self.duong_dan}"
            )

        if not self.duong_dan.is_file():
            raise ThieuTepError(
                f"Duong dan khong phai tep: {self.duong_dan}"
            )


class NguonCsv(NguonDuLieu):
    """Nguon du lieu duoc doc tu tep CSV."""

    def doc(self) -> pd.DataFrame:
        """Doc tep CSV va tra ve DataFrame."""

        self.kiem_tra_ton_tai()

        bang = pd.read_csv(self.duong_dan)

        if bang.empty:
            raise ValueError(
                f"Tep du lieu rong: {self.duong_dan.name}"
            )

        NHAT_KY.info(
            "Da doc %s: %s dong, %s cot.",
            self.duong_dan.name,
            len(bang),
            len(bang.columns),
        )

        return bang


class NguonSanPhamTrongDon(NguonDuLieu):
    """Nguon chi tiet san pham trong cac don hang prior."""

    def doc(
        self,
        kich_thuoc_khoi: int = 500_000,
    ) -> pd.DataFrame:
        """Doc tep lon theo tung khoi va ket hop thanh DataFrame."""

        if kich_thuoc_khoi <= 0:
            raise ValueError(
                "Kich thuoc khoi phai lon hon 0."
            )

        self.kiem_tra_ton_tai()

        cac_khoi = pd.read_csv(
            self.duong_dan,
            chunksize=kich_thuoc_khoi,
        )

        danh_sach_khoi = list(cac_khoi)

        if not danh_sach_khoi:
            raise ValueError(
                f"Tep du lieu rong: {self.duong_dan.name}"
            )

        bang = pd.concat(
            danh_sach_khoi,
            ignore_index=True,
        )

        NHAT_KY.info(
            "Da doc %s: %s dong, %s cot.",
            self.duong_dan.name,
            len(bang),
            len(bang.columns),
        )

        return bang


class BoNap:
    """Quan ly viec nap va ket hop cac bang du lieu Instacart."""

    def __init__(
        self,
        thu_muc_du_lieu: Path,
        kich_thuoc_khoi: int = 500_000,
    ):
        self.thu_muc_du_lieu = Path(thu_muc_du_lieu)

        if kich_thuoc_khoi <= 0:
            raise ValueError(
                "Kich thuoc khoi phai lon hon 0."
            )

        self.kich_thuoc_khoi = kich_thuoc_khoi

    def _duong_dan(self, ten_tep: str) -> Path:
        """Lay duong dan day du cua tep du lieu."""

        return self.thu_muc_du_lieu / ten_tep

    def _doc_csv(self, ten_tep: str) -> pd.DataFrame:
        """Doc mot tep CSV thong thuong."""

        nguon = NguonCsv(
            self._duong_dan(ten_tep)
        )

        return nguon.doc()

    def _ghep(
        self,
        chinh: pd.DataFrame,
        phu: pd.DataFrame,
        cot_khoa: str,
    ) -> pd.DataFrame:
        """Ghep hai bang bang LEFT JOIN va kiem tra khoa."""

        if cot_khoa not in chinh.columns:
            raise ThieuCotError(
                f"Bang chinh khong co cot khoa {cot_khoa}."
            )

        if cot_khoa not in phu.columns:
            raise ThieuCotError(
                f"Bang phu khong co cot khoa {cot_khoa}."
            )

        # Khoa cua bang phu khong duoc thieu.
        if phu[cot_khoa].isna().any():
            raise ValueError(
                f"Bang phu co khoa {cot_khoa} bi thieu."
            )

        # Xac dinh quan he khoa khi ghep.
        if cot_khoa == "order_id":
            quan_he = "one_to_many"
        else:
            quan_he = "many_to_one"

            if phu[cot_khoa].duplicated().any():
                raise ValueError(
                    f"Bang phu co khoa {cot_khoa} bi trung lap."
                )

        return chinh.merge(
            phu,
            on=cot_khoa,
            how="left",
            validate=quan_he,
        )

    def nap(self) -> pd.DataFrame:
        """Nap va ket hop du lieu, chi lay cac don hang prior."""

        # 1. Doc thong tin don hang.
        orders = self._doc_csv(
            TEN_TEP["don_hang"]
        )

        if "eval_set" not in orders.columns:
            raise ThieuCotError(
                "Bang orders khong co cot eval_set."
            )

        if "order_id" not in orders.columns:
            raise ThieuCotError(
                "Bang orders khong co cot order_id."
            )

        # 2. Chi giu lai cac don hang prior.
        orders = orders.loc[
            orders["eval_set"].eq("prior")
        ].copy()

        if orders.empty:
            raise ValueError(
                "Khong co don hang prior trong orders.csv."
            )

        if orders["order_id"].isna().any():
            raise ValueError(
                "Bang orders co order_id bi thieu."
            )

        if orders["order_id"].duplicated().any():
            raise ValueError(
                "Bang orders co order_id bi trung lap."
            )

        NHAT_KY.info(
            "So don hang prior: %s.",
            len(orders),
        )

        # 3. Doc chi tiet san pham trong don prior.
        nguon_prior = NguonSanPhamTrongDon(
            self._duong_dan(
                TEN_TEP["chi_tiet_don_truoc"]
            )
        )

        prior = nguon_prior.doc(
            kich_thuoc_khoi=self.kich_thuoc_khoi
        )

        # 4. Doc cac bang danh muc.
        products = self._doc_csv(
            TEN_TEP["san_pham"]
        )

        aisles = self._doc_csv(
            TEN_TEP["ke_hang"]
        )

        departments = self._doc_csv(
            TEN_TEP["nganh_hang"]
        )

        # 5. Kiem tra khoa cua cac bang danh muc.
        cac_khoa = {
            "products": (products, "product_id"),
            "aisles": (aisles, "aisle_id"),
            "departments": (departments, "department_id"),
        }

        for ten_bang, (bang, cot_khoa) in cac_khoa.items():
            if cot_khoa not in bang.columns:
                raise ThieuCotError(
                    f"Bang {ten_bang} khong co cot {cot_khoa}."
                )

        # 6. Ghep don hang voi chi tiet san pham prior.
        bang = self._ghep(
            orders,
            prior,
            "order_id",
        )

        # 7. Ghep thong tin san pham.
        bang = self._ghep(
            bang,
            products,
            "product_id",
        )

        # 8. Ghep ten aisle.
        bang = self._ghep(
            bang,
            aisles,
            "aisle_id",
        )

        # 9. Ghep ten department.
        bang = self._ghep(
            bang,
            departments,
            "department_id",
        )

        NHAT_KY.info(
            "Nap du lieu hoan tat: %s dong, %s cot.",
            len(bang),
            len(bang.columns),
        )

        return bang


def nap_du_lieu(
    duong_dan: Path,
    kich_thuoc_khoi: int = 500_000,
) -> pd.DataFrame:
    """Ham cong khai de nap du lieu Instacart."""

    bo_nap = BoNap(
        duong_dan,
        kich_thuoc_khoi,
    )

    return bo_nap.nap()
