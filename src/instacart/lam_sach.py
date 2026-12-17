
"""Lop va ham lam sach du lieu Instacart:
ep kieu, chuan hoa danh muc, bo trung va thong ke xu ly."""

from __future__ import annotations

import logging
import re

import numpy as np
import pandas as pd
from pandas.api import types as kieu


NHAT_KY = logging.getLogger("instacart.lam_sach")


class ThieuCotError(ValueError):
    """Loi khi bang du lieu thieu cot bat buoc."""


class DuLieuRongError(ValueError):
    """Loi khi bang du lieu khong co dong."""


class CotToanThieuError(ValueError):
    """Loi khi cot khoa chinh chi co gia tri thieu."""


class LamSach:
    """Lam sach bang du lieu Instacart da duoc hop nhat."""

    COT_BAT_BUOC = ["order_id", "product_id"]

    COT_SO = [
        "order_id",
        "user_id",
        "order_number",
        "order_dow",
        "order_hour_of_day",
        "days_since_prior_order",
        "product_id",
        "add_to_cart_order",
        "reordered",
        "aisle_id",
        "department_id",
    ]

    COT_DANH_MUC = ["eval_set", "aisle", "department"]

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam sach bang, khong thay doi du lieu dau vao.

        Tham so:
            df: bang du lieu Instacart da hop nhat.

        Tra ve:
            Bang moi da duoc lam sach.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            DuLieuRongError: khi bang khong co dong.
            CotToanThieuError: khi cot khoa chinh toan gia tri thieu.
        """
        self._kiem_tra(df)

        vao = len(df)
        NHAT_KY.info("Bat dau lam sach: %d dong vao", vao)

        bang = df.copy(deep=True)

        bang = self._chuan_hoa_chu(bang)
        bang = self._ep_kieu(bang)

        bang = self._loai(
            bang,
            bang.dropna(subset=self.COT_BAT_BUOC),
            "thieu ma don hang hoac ma san pham",
        )

        bang = self._bo_trung(bang)

        bang = self._loai_khong_hop_le(bang)

        bang = bang.reset_index(drop=True)

        NHAT_KY.info(
            "Ket thuc lam sach: %d dong ra, %d dong bi loai",
            len(bang),
            vao - len(bang),
        )

        return bang

    @classmethod
    def _kiem_tra(cls, df: pd.DataFrame) -> None:
        """Kiem tra bang dau vao."""
        if not isinstance(df, pd.DataFrame):
            raise TypeError("Du lieu dau vao phai la pandas DataFrame.")

        if df.empty:
            raise DuLieuRongError("Bang du lieu khong co dong.")

        thieu = [cot for cot in cls.COT_BAT_BUOC if cot not in df.columns]

        if thieu:
            raise ThieuCotError(f"Thieu cot bat buoc: {thieu}")

        if df[cls.COT_BAT_BUOC].isna().all(axis=0).any():
            cot_loi = df[cls.COT_BAT_BUOC].columns[
                df[cls.COT_BAT_BUOC].isna().all()
            ].tolist()

            raise CotToanThieuError(
                f"Cot khoa chinh toan gia tri thieu: {cot_loi}"
            )

    def _chuan_hoa_chu(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa khoang trang va chu viet trong cac cot danh muc."""

        cot_chu = [
            cot for cot in ["product_name", "aisle", "department", "eval_set"]
            if cot in bang.columns
        ]

        for cot in cot_chu:
            bang[cot] = bang[cot].map(
                lambda gia_tri: (
                    re.sub(r"\s+", " ", gia_tri).strip()
                    if isinstance(gia_tri, str)
                    else gia_tri
                )
            )

        for cot in ["aisle", "department", "eval_set"]:
            if cot in bang.columns:
                bang[cot] = bang[cot].map(
                    lambda gia_tri: (
                        gia_tri.casefold()
                        if isinstance(gia_tri, str)
                        else gia_tri
                    )
                )

        return bang

    def _ep_kieu(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Ep cac cot so ve dang so; gia tri khong hop le thanh NaN."""

        for cot in self.COT_SO:
            if cot in bang.columns:
                bang[cot] = pd.to_numeric(
                    bang[cot],
                    errors="coerce",
                )

        return bang

    def _bo_trung(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Loai ban ghi trung theo cap ma don hang va ma san pham."""

        truoc = len(bang)

        bang = bang.drop_duplicates(
            subset=["order_id", "product_id"],
            keep="first",
        )

        if len(bang) < truoc:
            NHAT_KY.info("Loai %d dong trung lap", truoc - len(bang))

        return bang

    def _loai_khong_hop_le(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Loai cac gia tri so nam ngoai mien gia tri hop le."""

        dieu_kien = pd.Series(True, index=bang.index)

        # Thu trong tuan: tu 0 den 6.
        if "order_dow" in bang.columns:
            dieu_kien &= bang["order_dow"].between(0, 6) | bang[
                "order_dow"
            ].isna()

        # Gio dat hang: tu 0 den 23.
        if "order_hour_of_day" in bang.columns:
            dieu_kien &= bang["order_hour_of_day"].between(
                0, 23
            ) | bang["order_hour_of_day"].isna()

        # So lan dat hang phai lon hon hoac bang 1.
        if "order_number" in bang.columns:
            dieu_kien &= (bang["order_number"] >= 1) | bang[
                "order_number"
            ].isna()

        # Vi tri san pham trong gio hang phai lon hon hoac bang 1.
        if "add_to_cart_order" in bang.columns:
            dieu_kien &= (bang["add_to_cart_order"] >= 1) | bang[
                "add_to_cart_order"
            ].isna()

        # reordered chi nhan 0 hoac 1.
        if "reordered" in bang.columns:
            dieu_kien &= bang["reordered"].isin([0, 1]) | bang[
                "reordered"
            ].isna()

        return self._loai(
            bang,
            bang[dieu_kien],
            "gia tri nam ngoai mien hop le",
        )

    @staticmethod
    def _loai(
        truoc: pd.DataFrame,
        sau: pd.DataFrame,
        ly_do: str,
    ) -> pd.DataFrame:
        """Ghi nhat ky so dong bi loai trong tung buoc."""

        if len(truoc) != len(sau):
            NHAT_KY.info(
                "Loai %d dong: %s",
                len(truoc) - len(sau),
                ly_do,
            )

        return sau


class ThongKeLamSach:
    """Thong ke cac loi du lieu truoc va sau khi lam sach."""

    COT_BAT_BUOC = ["order_id", "product_id"]

    COT_SO = LamSach.COT_SO

    COT_DANH_MUC = LamSach.COT_DANH_MUC

    def dem(
        self,
        truoc: pd.DataFrame,
        sau: pd.DataFrame,
    ) -> dict[str, int]:
        """Dem so loi da duoc xu ly.

        Tra ve:
            Tu dien gom:
            gia_tri_thieu,
            ban_ghi_trung,
            kieu_sai,
            danh_muc_chuan_hoa.
        """

        for bang in (truoc, sau):
            thieu = [
                cot for cot in self.COT_BAT_BUOC
                if cot not in bang.columns
            ]

            if thieu:
                raise ThieuCotError(
                    f"Thieu cot bat buoc: {thieu}"
                )

        cac_dem = {
            "gia_tri_thieu": self._thieu,
            "ban_ghi_trung": self._trung,
            "kieu_sai": self._kieu_sai,
            "danh_muc_chuan_hoa": self._danh_muc_chua_chuan,
        }

        return {
            ten: max(0, int(ham(truoc) - ham(sau)))
            for ten, ham in cac_dem.items()
        }

    def _thieu(self, bang: pd.DataFrame) -> int:
        """Dem so o thieu trong cac cot khoa chinh."""

        return int(
            bang[self.COT_BAT_BUOC].isna().sum().sum()
        )

    def _trung(self, bang: pd.DataFrame) -> int:
        """Dem so ban ghi trung theo order_id va product_id."""

        return int(
            bang.duplicated(
                subset=["order_id", "product_id"],
                keep="first",
            ).sum()
        )

    def _kieu_sai(self, bang: pd.DataFrame) -> int:
        """Dem cac o co gia tri nhung khong ep duoc sang kieu so."""

        tong = 0

        for cot in self.COT_SO:
            if cot not in bang.columns:
                continue

            if not kieu.is_numeric_dtype(bang[cot]):
                so = pd.to_numeric(
                    bang[cot],
                    errors="coerce",
                )

                tong += int(
                    (bang[cot].notna() & so.isna()).sum()
                )

        return tong

    def _danh_muc_chua_chuan(self, bang: pd.DataFrame) -> int:
        """Dem cac gia tri danh muc chua duoc chuan hoa."""

        tong = 0

        for cot in self.COT_DANH_MUC:
            if cot not in bang.columns:
                continue

            gia_tri = bang[cot].dropna()

            chuan = gia_tri.map(
                lambda x: (
                    re.sub(r"\s+", " ", x).strip().casefold()
                    if isinstance(x, str)
                    else x
                )
            )

            tong += int((gia_tri != chuan).sum())

        return tong


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang du lieu Instacart.

    Tham so:
        df: bang du lieu Instacart da hop nhat.

    Tra ve:
        Bang moi da lam sach.

    Ngoai le:
        ThieuCotError: khi thieu cot bat buoc.
        DuLieuRongError: khi bang khong co dong.
        CotToanThieuError: khi cot khoa chinh toan gia tri thieu.
    """

    return LamSach().lam_sach(df)


def thong_ke_lam_sach(
    truoc: pd.DataFrame,
    sau: pd.DataFrame,
) -> dict[str, int]:
    """Thong ke so loi du lieu da duoc xu ly."""

    return ThongKeLamSach().dem(truoc, sau)
