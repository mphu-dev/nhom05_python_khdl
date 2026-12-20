"""Lop va ham lam sach du lieu Instacart:
ep kieu, chuan hoa danh muc, bo trung va thong ke xu ly."""

from __future__ import annotations

import logging
import re

import pandas as pd
from pandas.api import types as kieu


NHAT_KY = logging.getLogger("instacart.lam_sach")


class ThieuCotError(ValueError):
    """Loi khi bang du lieu thieu cot bat buoc."""


class DuLieuRongError(ValueError):
    """Loi khi bang du lieu khong co dong."""


class CotToanThieuError(ValueError):
    """Loi khi cot bat buoc chi co gia tri thieu."""


class LamSach:
    """Lam sach bang du lieu Instacart da duoc hop nhat."""

    COT_BAT_BUOC = [
        "order_id",
        "user_id",
        "product_id",
        "department",
        "reordered",
    ]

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

    COT_DANH_MUC = [
        "product_name",
        "aisle",
        "department",
        "eval_set",
    ]

    MIEN_GIA_TRI = {
        "order_dow": (0, 6),
        "order_hour_of_day": (0, 23),
        "days_since_prior_order": (0, 30),
        "order_number": (1, None),
        "add_to_cart_order": (1, None),
        "reordered": (0, 1),
    }

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam sach bang va khong thay doi du lieu dau vao."""

        self._kiem_tra(df)

        vao = len(df)
        NHAT_KY.info("Bat dau lam sach: %d dong vao", vao)

        bang = df.copy(deep=True)

        bang = self._chuan_hoa_chu(bang)
        bang = self._ep_kieu(bang)

        # Loai dong thieu gia tri tai cac cot bat buoc.
        bang = self._loai(
            bang,
            bang.dropna(subset=self.COT_BAT_BUOC),
            "thieu gia tri tai cot bat buoc",
        )

        # Loai ban ghi trung theo ma don va ma san pham.
        bang = self._bo_trung(bang)

        # Loai cac gia tri nam ngoai mien hop le.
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
        """Kiem tra bang du lieu dau vao."""

        if not isinstance(df, pd.DataFrame):
            raise TypeError(
                "Du lieu dau vao phai la pandas DataFrame."
            )

        if df.empty:
            raise DuLieuRongError(
                "Bang du lieu khong co dong."
            )

        thieu = [
            cot for cot in cls.COT_BAT_BUOC
            if cot not in df.columns
        ]

        if thieu:
            raise ThieuCotError(
                f"Thieu cot bat buoc: {thieu}"
            )

        cot_toan_thieu = [
            cot for cot in cls.COT_BAT_BUOC
            if df[cot].isna().all()
        ]

        if cot_toan_thieu:
            raise CotToanThieuError(
                "Cot bat buoc toan gia tri thieu: "
                f"{cot_toan_thieu}"
            )

    def _chuan_hoa_chu(
        self,
        bang: pd.DataFrame,
    ) -> pd.DataFrame:
        """Chuan hoa khoang trang va chu viet trong danh muc."""

        for cot in self.COT_DANH_MUC:
            if cot not in bang.columns:
                continue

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

    def _ep_kieu(
        self,
        bang: pd.DataFrame,
    ) -> pd.DataFrame:
        """Ep cac cot so ve dang so."""

        for cot in self.COT_SO:
            if cot in bang.columns:
                bang[cot] = pd.to_numeric(
                    bang[cot],
                    errors="coerce",
                )

        return bang

    def _bo_trung(
        self,
        bang: pd.DataFrame,
    ) -> pd.DataFrame:
        """Loai ban ghi trung theo order_id va product_id."""

        truoc = len(bang)

        bang = bang.drop_duplicates(
            subset=["order_id", "product_id"],
            keep="first",
        )

        if len(bang) < truoc:
            NHAT_KY.info(
                "Loai %d dong trung lap",
                truoc - len(bang),
            )

        return bang

    def _loai_khong_hop_le(
        self,
        bang: pd.DataFrame,
    ) -> pd.DataFrame:
        """Loai cac dong co gia tri nam ngoai mien hop le."""

        dieu_kien = pd.Series(
            True,
            index=bang.index,
        )

        for cot, (min_value, max_value) in self.MIEN_GIA_TRI.items():
            if cot not in bang.columns:
                continue

            hop_le = bang[cot].notna()

            if min_value is not None:
                hop_le &= bang[cot] >= min_value

            if max_value is not None:
                hop_le &= bang[cot] <= max_value

            # Cho phep thieu days_since_prior_order.
            if cot == "days_since_prior_order":
                hop_le |= bang[cot].isna()

            dieu_kien &= hop_le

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
        """Ghi nhat ky so dong bi loai."""

        so_loai = len(truoc) - len(sau)

        if so_loai > 0:
            NHAT_KY.info(
                "Loai %d dong: %s",
                so_loai,
                ly_do,
            )

        return sau


class ThongKeLamSach:
    """Thong ke loi du lieu truoc va sau khi lam sach."""

    COT_BAT_BUOC = LamSach.COT_BAT_BUOC
    COT_SO = LamSach.COT_SO
    COT_DANH_MUC = LamSach.COT_DANH_MUC

    def dem(
        self,
        truoc: pd.DataFrame,
        sau: pd.DataFrame,
    ) -> dict[str, int]:
        """Thong ke cac loi du lieu da duoc xu ly."""

        for bang in (truoc, sau):
            if not isinstance(bang, pd.DataFrame):
                raise TypeError(
                    "Du lieu thong ke phai la pandas DataFrame."
                )

            thieu = [
                cot for cot in self.COT_BAT_BUOC
                if cot not in bang.columns
            ]

            if thieu:
                raise ThieuCotError(
                    f"Thieu cot bat buoc: {thieu}"
                )

        return {
            "gia_tri_thieu": max(
                0,
                self._thieu(truoc) - self._thieu(sau),
            ),
            "ban_ghi_trung": max(
                0,
                self._trung(truoc) - self._trung(sau),
            ),
            "kieu_sai": max(
                0,
                self._kieu_sai(truoc) - self._kieu_sai(sau),
            ),
            "danh_muc_chuan_hoa": max(
                0,
                self._danh_muc_chua_chuan(truoc)
                - self._danh_muc_chua_chuan(sau),
            ),
            "gia_tri_ngoai_mien": max(
                0,
                self._ngoai_mien(truoc)
                - self._ngoai_mien(sau),
            ),
        }

    def _thieu(self, bang: pd.DataFrame) -> int:
        """Dem so o thieu trong cac cot bat buoc."""

        return int(
            bang[self.COT_BAT_BUOC].isna().sum().sum()
        )

    @staticmethod
    def _trung(bang: pd.DataFrame) -> int:
        """Dem so ban ghi trung theo cap ma don va ma san pham."""

        return int(
            bang.duplicated(
                subset=["order_id", "product_id"],
                keep="first",
            ).sum()
        )

    def _kieu_sai(self, bang: pd.DataFrame) -> int:
        """Dem cac o co gia tri khong ep duoc sang kieu so."""

        tong = 0

        for cot in self.COT_SO:
            if cot not in bang.columns:
                continue

            so = pd.to_numeric(
                bang[cot],
                errors="coerce",
            )

            tong += int(
                (bang[cot].notna() & so.isna()).sum()
            )

        return tong

    def _danh_muc_chua_chuan(
        self,
        bang: pd.DataFrame,
    ) -> int:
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

    def _ngoai_mien(self, bang: pd.DataFrame) -> int:
        """Dem so o co gia tri nam ngoai mien hop le."""

        tong = 0

        for cot, (min_value, max_value) in LamSach.MIEN_GIA_TRI.items():
            if cot not in bang.columns:
                continue

            khong_hop_le = bang[cot].notna()

            if min_value is not None:
                khong_hop_le &= bang[cot] < min_value

            if max_value is not None:
                khong_hop_le |= (
                    bang[cot].notna()
                    & (bang[cot] > max_value)
                )

            tong += int(khong_hop_le.sum())

        return tong


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Ham lam sach du lieu Instacart."""

    return LamSach().lam_sach(df)


def thong_ke_lam_sach(
    truoc: pd.DataFrame,
    sau: pd.DataFrame,
) -> dict[str, int]:
    """Ham thong ke cac loi du lieu da duoc xu ly."""

    return ThongKeLamSach().dem(truoc, sau)
