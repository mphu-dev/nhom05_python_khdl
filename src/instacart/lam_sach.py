"""Lop va ham lam sach du lieu Instacart:
ep kieu, chuan hoa danh muc, bo trung va thong ke xu ly."""

from __future__ import annotations

import logging
import re

import pandas as pd

from .lop_co_so import (
    DuLieuRongError,
    ThieuCotError,
)


NHAT_KY = logging.getLogger("instacart.lam_sach")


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

    COT_SO_NGUYEN = COT_SO.copy()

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

        so_dong_dau = len(df)

        NHAT_KY.info("=" * 72)
        NHAT_KY.info("THONG KE DU LIEU TRUOC KHI LAM SACH")
        NHAT_KY.info("So dong ban dau: %d", so_dong_dau)

        # 1. Thong ke gia tri thieu truoc khi xu ly.
        thieu_theo_cot = df.isna().sum()

        for cot, so_thieu in thieu_theo_cot.items():
            if so_thieu > 0:
                NHAT_KY.info(
                    "Cot '%s': %d o bi thieu",
                    cot,
                    int(so_thieu),
                )

        so_o_thieu = int(df.isna().sum().sum())
        so_dong_co_thieu = int(
            df.isna().any(axis=1).sum()
        )

        NHAT_KY.info(
            "Tong so o du lieu bi thieu: %d",
            so_o_thieu,
        )

        NHAT_KY.info(
            "Tong so dong co it nhat mot gia tri thieu: %d",
            so_dong_co_thieu,
        )

        bang = df.copy(deep=True)

        # 2. Xu ly days_since_prior_order bi thieu.
        # Gia tri 0 dai dien cho don hang dau tien.
        if "days_since_prior_order" in bang.columns:
            so_thieu_ngay = int(
                bang["days_since_prior_order"].isna().sum()
            )

            bang["days_since_prior_order"] = (
                bang["days_since_prior_order"].fillna(0)
            )

            if so_thieu_ngay > 0:
                NHAT_KY.info(
                    "Da dien 0 cho %d o thieu "
                    "tai days_since_prior_order.",
                    so_thieu_ngay,
                )

        # 3. Xoa cac dong van con gia tri thieu
        # o bat ky cot nao.
        so_dong_truoc_xoa_thieu = len(bang)

        bang = bang.dropna().copy()

        so_dong_thieu_bi_xoa = (
            so_dong_truoc_xoa_thieu - len(bang)
        )

        NHAT_KY.info(
            "So dong bi xoa do con gia tri thieu: %d",
            so_dong_thieu_bi_xoa,
        )

        NHAT_KY.info(
            "So dong con lai sau khi xu ly gia tri thieu: %d",
            len(bang),
        )

        # 4. Chuan hoa cac cot danh muc.
        bang = self._chuan_hoa_chu(bang)

        # 5. Ep kieu va loai dong co gia tri so khong hop le.
        bang = self._ep_kieu(bang)

        # 6. Loai cac dong co gia tri ngoai mien hop le.
        bang = self._loai_khong_hop_le(bang)

        # 7. Loai ban ghi trung theo ma don va ma san pham.
        bang = self._bo_trung(bang)

        bang = bang.reset_index(drop=True)

        # 8. Thong ke ket qua sau khi lam sach.
        so_dong_sau = len(bang)
        so_dong_bi_loai = so_dong_dau - so_dong_sau

        NHAT_KY.info("=" * 72)
        NHAT_KY.info("THONG KE SAU KHI LAM SACH")
        NHAT_KY.info("So dong ban dau: %d", so_dong_dau)
        NHAT_KY.info(
            "So dong bi loai do thieu du lieu: %d",
            so_dong_thieu_bi_xoa,
        )
        NHAT_KY.info(
            "So dong con lai sau khi xu ly thieu: %d",
            so_dong_truoc_xoa_thieu - so_dong_thieu_bi_xoa,
        )
        NHAT_KY.info(
            "Tong so dong bi loai: %d",
            so_dong_bi_loai,
        )
        NHAT_KY.info(
            "So dong con lai: %d",
            so_dong_sau,
        )
        NHAT_KY.info(
            "Ty le dong bi loai: %.2f%%",
            so_dong_bi_loai / so_dong_dau * 100
            if so_dong_dau else 0,
        )
        NHAT_KY.info("=" * 72)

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
            cot
            for cot in cls.COT_BAT_BUOC
            if cot not in df.columns
        ]

        if thieu:
            raise ThieuCotError(
                f"Thieu cot bat buoc: {thieu}"
            )

    def _chuan_hoa_chu(
        self,
        bang: pd.DataFrame,
    ) -> pd.DataFrame:
        """Chuan hoa khoang trang va chu trong cac cot danh muc."""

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
            if cot not in bang.columns:
                continue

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
        """Ep kieu so va loai dong co gia tri khong hop le."""

        hop_le = pd.Series(
            True,
            index=bang.index,
        )

        cac_cot_so = {}

        for cot in self.COT_SO:
            if cot not in bang.columns:
                continue

            gia_tri_goc = bang[cot]

            so = pd.to_numeric(
                gia_tri_goc,
                errors="coerce",
            )

            # Phat hien gia tri khong chuyen duoc sang so.
            khong_chuyen_duoc = (
                gia_tri_goc.notna() & so.isna()
            )

            if khong_chuyen_duoc.any():
                NHAT_KY.info(
                    "Cot '%s': loai %d gia tri khong chuyen duoc",
                    cot,
                    int(khong_chuyen_duoc.sum()),
                )

            hop_le &= ~khong_chuyen_duoc

            # Phat hien gia tri khong phai so nguyen.
            co_thap_phan = (
                so.notna()
                & (so % 1 != 0)
            )

            if co_thap_phan.any():
                NHAT_KY.info(
                    "Cot '%s': loai %d gia tri khong phai so nguyen",
                    cot,
                    int(co_thap_phan.sum()),
                )

            hop_le &= ~co_thap_phan

            cac_cot_so[cot] = so

        # Loai dong co gia tri so khong hop le.
        bang = self._loai(
            bang,
            bang.loc[hop_le].copy(),
            "gia tri so khong chuyen duoc hoac khong phai so nguyen",
        )

        # Gan lai cac cot so sau khi loai dong loi.
        for cot, so in cac_cot_so.items():
            bang[cot] = so.loc[bang.index]

        # Ep kieu so nguyen cho cac cot so.
        for cot in self.COT_SO_NGUYEN:
            if cot not in bang.columns:
                continue

            if bang[cot].isna().any():
                bang[cot] = bang[cot].astype("Int64")
            else:
                bang[cot] = bang[cot].astype("int64")

        return bang

    def _bo_trung(
        self,
        bang: pd.DataFrame,
    ) -> pd.DataFrame:
        """Loai ban ghi trung theo order_id va product_id."""

        so_dong_truoc = len(bang)

        bang = bang.drop_duplicates(
            subset=["order_id", "product_id"],
            keep="first",
        )

        so_dong_loai = so_dong_truoc - len(bang)

        if so_dong_loai > 0:
            NHAT_KY.info(
                "Loai %d dong trung lap",
                so_dong_loai,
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

        so_dong_loai = len(truoc) - len(sau)

        if so_dong_loai > 0:
            NHAT_KY.info(
                "Loai %d dong: %s",
                so_dong_loai,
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
                cot
                for cot in self.COT_BAT_BUOC
                if cot not in bang.columns
            ]

            if thieu:
                raise ThieuCotError(
                    f"Thieu cot bat buoc: {thieu}"
                )

        # Tinh so dong thieu sau khi dien 0 cho
        # days_since_prior_order.
        truoc_sau_dien = truoc.copy()

        if "days_since_prior_order" in truoc_sau_dien.columns:
            truoc_sau_dien["days_since_prior_order"] = (
                truoc_sau_dien["days_since_prior_order"].fillna(0)
            )

        dong_thieu_bi_loai = int(
            truoc_sau_dien.isna().any(axis=1).sum()
        )

        return {
            "so_dong_truoc": int(len(truoc)),
            "so_dong_sau": int(len(sau)),
            "so_dong_bi_loai": int(len(truoc) - len(sau)),

            "o_thieu_truoc": int(
                truoc.isna().sum().sum()
            ),

            "dong_co_thieu_truoc": int(
                truoc.isna().any(axis=1).sum()
            ),

            "dong_thieu_bi_loai": dong_thieu_bi_loai,

            "o_thieu_sau": int(
                sau.isna().sum().sum()
            ),

            "dong_co_thieu_sau": int(
                sau.isna().any(axis=1).sum()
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

    @staticmethod
    def _trung(
        bang: pd.DataFrame,
    ) -> int:
        """Dem so ban ghi trung theo ma don va ma san pham."""

        return int(
            bang.duplicated(
                subset=["order_id", "product_id"],
                keep="first",
            ).sum()
        )

    def _kieu_sai(
        self,
        bang: pd.DataFrame,
    ) -> int:
        """Dem gia tri khong chuyen duoc hoac khong phai so nguyen."""

        tong = 0

        for cot in self.COT_SO:
            if cot not in bang.columns:
                continue

            gia_tri_goc = bang[cot]

            so = pd.to_numeric(
                gia_tri_goc,
                errors="coerce",
            )

            khong_chuyen_duoc = (
                gia_tri_goc.notna() & so.isna()
            )

            co_thap_phan = (
                so.notna()
                & (so % 1 != 0)
            )

            tong += int(
                khong_chuyen_duoc.sum()
                + co_thap_phan.sum()
            )

        return tong

    def _danh_muc_chua_chuan(
        self,
        bang: pd.DataFrame,
    ) -> int:
        """Dem cac o danh muc chua duoc chuan hoa."""

        tong = 0

        for cot in self.COT_DANH_MUC:
            if cot not in bang.columns:
                continue

            gia_tri = bang[cot].dropna()

            chuan = gia_tri.map(
                lambda x: (
                    re.sub(r"\s+", " ", x).strip()
                    if isinstance(x, str)
                    else x
                )
            )

            if cot in ["aisle", "department", "eval_set"]:
                chuan = chuan.map(
                    lambda x: (
                        x.casefold()
                        if isinstance(x, str)
                        else x
                    )
                )

            tong += int(
                (gia_tri != chuan).sum()
            )

        return tong

    def _ngoai_mien(
        self,
        bang: pd.DataFrame,
    ) -> int:
        """Dem so o co gia tri nam ngoai mien hop le."""

        tong = 0

        for cot, (min_value, max_value) in LamSach.MIEN_GIA_TRI.items():
            if cot not in bang.columns:
                continue

            so = pd.to_numeric(
                bang[cot],
                errors="coerce",
            )

            khong_hop_le = pd.Series(
                False,
                index=bang.index,
            )

            if min_value is not None:
                khong_hop_le |= (
                    so.notna() & (so < min_value)
                )

            if max_value is not None:
                khong_hop_le |= (
                    so.notna() & (so > max_value)
                )

            tong += int(
                khong_hop_le.sum()
            )

        return tong


def lam_sach(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Ham lam sach du lieu Instacart."""

    return LamSach().lam_sach(df)


def thong_ke_lam_sach(
    truoc: pd.DataFrame,
    sau: pd.DataFrame,
) -> dict[str, int]:
    """Ham thong ke cac loi du lieu da duoc xu ly."""

    return ThongKeLamSach().dem(truoc, sau)
