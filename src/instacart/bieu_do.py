"""Lop va ham ve bieu do: moi bieu do tra loi mot phan cua cau hoi phan tich.

Ban nay tu chua du (khong can cau_hinh/lop_co_so/phan_tich), doc truc tiep
tep instacart_sach_c.csv. Chay thu:  python bieu_do.py instacart_sach_c.csv ket_qua
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.figure import Figure

DPI = 150
KICH_THUOC = (10, 6)
DINH_DANG = "png"
SO_LUOT_MUA_TOI_THIEU = 30   # nganh hang can it nhat chung nay dong de duoc ve
TOP_N = 10
TEN_THU = ("Chủ nhật", "Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy")
MIEN_THU = (0, 6)
MIEN_GIO = (0, 23)
MIEN_SO_NGAY = (0, 30)

MAU_CHINH = "#3b7dd8"
MAU_NHAN_MANH = "#d9534f"
MAU_PHU = "#5aa469"

COT = {
    "ma_don": "order_id",
    "thu_trong_tuan": "order_dow",
    "gio": "order_hour_of_day",
    "so_ngay_tu_lan_truoc": "days_since_prior_order",
    "mua_lai": "reordered",
    "nganh_hang": "department",
}


class ThieuCotError(ValueError):
    """Bang thieu cot can thiet."""


class DuLieuRongError(ValueError):
    """Khong du du lieu de ve."""


class MienGiaTriError(ValueError):
    """Gia tri nam ngoai mien cho phep."""


class VeBieuDo:
    """Ve cac bieu do ket qua tu bang sach va luu thanh tep anh."""

    TEN_HINH = ("h1_nhu_cau_theo_gio", "h2_ty_le_mua_lai_theo_nganh",
                "h3_bien_dong_theo_thu", "h4_chu_ky_mua_lai")

    def __init__(self) -> None:
        """Kiem tra tham so ve.

        Ngoai le:
            ValueError: khi dpi < 150 hoac so ten thu khong khop mien thu.
        """
        thap, cao = MIEN_THU
        if DPI < 150:
            raise ValueError("DPI phai tu 150 tro len")
        if len(TEN_THU) != cao - thap + 1:
            raise ValueError("TEN_THU phai co dung so phan tu cua MIEN_THU")
        self._thap_thu = thap

    def ve(self, df: pd.DataFrame, thu_muc_ra: Path) -> list[Path]:
        """Ve toan bo bieu do; chi ghi tep sau khi tat ca hinh da dung xong.

        Tham so:
            df: bang du lieu da lam sach.
            thu_muc_ra: thu muc ghi tep anh (tao neu chua co).

        Tra ve:
            Danh sach duong dan cac tep da ghi, theo thu tu h1, h2, h3, h4.

        Ngoai le:
            ThieuCotError: khi thieu cot can thiet.
            DuLieuRongError: khi df rong hoac khong nganh hang nao du luot mua.
            MienGiaTriError: khi thu, gio hoac so ngay nam ngoai mien cho phep.
        """
        self._kiem_tra(df)
        bang_nganh = self._bang_nganh(df)
        du_dieu_kien = bang_nganh[bang_nganh["so_dong"] >= SO_LUOT_MUA_TOI_THIEU]
        if du_dieu_kien.empty:
            raise DuLieuRongError("Khong nganh hang nao du so luot mua toi thieu de ve")
        cac_hinh = [self._ve_nhu_cau_theo_gio(self._ma_tran(df)),
                    self._ve_ty_le_mua_lai(du_dieu_kien, float(df[COT["mua_lai"]].mean())),
                    self._ve_bien_dong_theo_thu(df, du_dieu_kien),
                    self._ve_chu_ky_mua_lai(df)]
        thu_muc_ra = Path(thu_muc_ra)
        thu_muc_ra.mkdir(parents=True, exist_ok=True)
        duong_dan = []
        for ten, hinh in zip(self.TEN_HINH, cac_hinh):
            dich = thu_muc_ra / f"{ten}.{DINH_DANG}"
            hinh.savefig(dich, dpi=DPI)
            duong_dan.append(dich)
        return duong_dan

    # ---------- kiem tra va tong hop so lieu ----------

    @staticmethod
    def _kiem_tra(df: pd.DataFrame) -> None:
        """Kiem tra cot, du lieu rong va mien gia tri."""
        thieu = [c for c in COT.values() if c not in df.columns]
        if thieu:
            raise ThieuCotError(f"Thieu cot: {thieu}")
        if df.empty:
            raise DuLieuRongError("Bang du lieu rong")
        for khoa, (thap, cao) in (("thu_trong_tuan", MIEN_THU), ("gio", MIEN_GIO)):
            cot = df[COT[khoa]]
            if cot.min() < thap or cot.max() > cao:
                raise MienGiaTriError(f"{COT[khoa]} nam ngoai mien {thap}..{cao}")
        so_ngay = df[COT["so_ngay_tu_lan_truoc"]].dropna()
        if not so_ngay.empty and (so_ngay.min() < MIEN_SO_NGAY[0]
                                  or so_ngay.max() > MIEN_SO_NGAY[1]):
            raise MienGiaTriError(f"{COT['so_ngay_tu_lan_truoc']} nam ngoai mien {MIEN_SO_NGAY}")

    def _bang_nganh(self, df: pd.DataFrame) -> pd.DataFrame:
        """So dong, ty le mua lai va he so bien thien theo thu cua tung nganh hang."""
        nganh, thu = COT["nganh_hang"], COT["thu_trong_tuan"]
        cac_thu = range(MIEN_THU[0], MIEN_THU[1] + 1)
        dong = []
        for ten, nhom in df.groupby(nganh):
            theo_thu = nhom[thu].value_counts().reindex(cac_thu, fill_value=0)
            dong.append({nganh: ten, "so_dong": len(nhom),
                         "ty_le_mua_lai": nhom[COT["mua_lai"]].mean(),
                         "he_so_bien_thien": theo_thu.std(ddof=0) / theo_thu.mean()})
        return pd.DataFrame(dong)

    @staticmethod
    def _ma_tran(df: pd.DataFrame) -> pd.DataFrame:
        """Ma tran so san pham ban ra: hang = thu, cot = gio (du 7 x 24 o)."""
        ma_tran = pd.crosstab(df[COT["thu_trong_tuan"]], df[COT["gio"]])
        return ma_tran.reindex(index=range(MIEN_THU[0], MIEN_THU[1] + 1),
                               columns=range(MIEN_GIO[0], MIEN_GIO[1] + 1), fill_value=0)

    # ---------- ve hinh ----------

    @staticmethod
    def _tao_hinh() -> Figure:
        """Tao khung hinh theo kich thuoc co dinh (khong dung pyplot)."""
        return Figure(figsize=KICH_THUOC, layout="constrained")

    def _nhan_thu(self, thu: int) -> str:
        """Ten thu trong tuan ung voi ma thu."""
        return TEN_THU[int(thu) - self._thap_thu]

    def _ve_nhu_cau_theo_gio(self, ma_tran: pd.DataFrame) -> Figure:
        """Ban do nhiet so san pham ban ra theo thu va gio: nhu cau tap trung khi nao."""
        gia_tri = ma_tran.to_numpy()
        hinh = self._tao_hinh()
        truc = hinh.subplots()
        anh = truc.imshow(gia_tri, aspect="auto", cmap="YlOrRd")
        truc.set_yticks(range(len(ma_tran.index)),
                        labels=[self._nhan_thu(t) for t in ma_tran.index])
        truc.set_xticks(range(len(ma_tran.columns)), labels=[str(g) for g in ma_tran.columns])
        hang, cot = np.unravel_index(gia_tri.argmax(), gia_tri.shape)
        truc.plot(cot, hang, marker="o", color="black", linestyle="none", label="Khung cao điểm")
        hinh.colorbar(anh, ax=truc, label="Số sản phẩm bán ra")
        truc.set_title("Nhu cầu mua sắm theo thứ trong tuần và giờ trong ngày")
        truc.set_xlabel("Giờ đặt hàng (giờ)")
        truc.set_ylabel(f"Thứ trong tuần (quy ước mã 0 = {TEN_THU[0]})")
        truc.legend(loc="lower right")
        return hinh

    def _ve_ty_le_mua_lai(self, du_dieu_kien: pd.DataFrame, ty_le_chung: float) -> Figure:
        """Cot ngang ty le mua lai cua cac nganh hang nhieu luot mua nhat, truc bat dau tu 0."""
        nganh = COT["nganh_hang"]
        top = du_dieu_kien.nlargest(TOP_N, "so_dong").sort_values("ty_le_mua_lai")
        hinh = self._tao_hinh()
        truc = hinh.subplots()
        cot = truc.barh(top[nganh].astype(str), top["ty_le_mua_lai"] * 100, color=MAU_CHINH,
                        label="Tỷ lệ mua lại của ngành")
        truc.bar_label(cot, fmt="%.1f%%", padding=3)
        truc.axvline(ty_le_chung * 100, color=MAU_NHAN_MANH, linestyle="--",
                     label=f"Trung bình chung ({ty_le_chung * 100:.1f}%)")
        truc.set_xlim(0, 100)
        truc.set_title(f"Tỷ lệ mua lại của {len(top)} ngành hàng có nhiều lượt mua nhất")
        truc.set_xlabel("Tỷ lệ sản phẩm được mua lại (% số sản phẩm bán ra)")
        truc.set_ylabel("Ngành hàng")
        truc.legend(loc="lower right")
        return hinh

    def _ve_bien_dong_theo_thu(self, df: pd.DataFrame, du_dieu_kien: pd.DataFrame) -> Figure:
        """Duong ty trong san luong theo thu: nganh bien dong nhat, on dinh nhat, ca thi truong."""
        nganh, thu = COT["nganh_hang"], COT["thu_trong_tuan"]
        he_so = du_dieu_kien.set_index(nganh)["he_so_bien_thien"]
        cac_ngay = list(range(MIEN_THU[0], MIEN_THU[1] + 1))

        def ty_trong(ma_thu: pd.Series) -> np.ndarray:
            theo_thu = ma_thu.value_counts().reindex(cac_ngay, fill_value=0)
            return (theo_thu / theo_thu.sum() * 100).to_numpy()

        duong = {}
        for ten, mo_ta in ((he_so.idxmax(), "biến động nhất"), (he_so.idxmin(), "ổn định nhất")):
            nhan = f"{ten} ({mo_ta}, hệ số biến thiên = {he_so[ten]:.2f})"
            duong[nhan] = ty_trong(df.loc[df[nganh] == ten, thu])
        duong["Tất cả ngành"] = ty_trong(df[thu])
        hinh = self._tao_hinh()
        truc = hinh.subplots()
        for (nhan, chuoi), mau in zip(duong.items(), (MAU_NHAN_MANH, MAU_PHU, "gray")):
            truc.plot(TEN_THU, chuoi, marker="o", color=mau, label=nhan)
        truc.set_ylim(bottom=0)
        truc.set_title("Phân bố nhu cầu theo thứ trong tuần: ngành biến động nhất và ổn định nhất")
        truc.set_xlabel("Thứ trong tuần")
        truc.set_ylabel("Tỷ trọng sản phẩm bán ra trong tuần (%)")
        truc.legend(loc="lower right")
        return hinh

    def _ve_chu_ky_mua_lai(self, df: pd.DataFrame) -> Figure:
        """Phan bo so ngay giua hai don lien tiep cua mot khach (moi don tinh mot lan)."""
        so_ngay, ma_don = COT["so_ngay_tu_lan_truoc"], COT["ma_don"]
        thap, cao = MIEN_SO_NGAY
        theo_don = df.drop_duplicates(subset=[ma_don])[so_ngay].dropna()
        if theo_don.empty:
            raise DuLieuRongError("Khong don hang nao co so ngay tu lan truoc")
        dem = theo_don.round().astype(int).value_counts().reindex(range(thap, cao + 1),
                                                                  fill_value=0)
        hinh = self._tao_hinh()
        truc = hinh.subplots()
        truc.bar(dem.index[:-1], dem.to_numpy()[:-1], color=MAU_CHINH,
                 label=f"Từ {thap} đến {cao - 1} ngày")
        truc.bar(dem.index[-1:], dem.to_numpy()[-1:], color=MAU_NHAN_MANH,
                 label=f"{cao} ngày trở lên (dữ liệu bị chặn ở {cao})")
        truc.ticklabel_format(axis="y", style="plain")
        truc.set_title("Chu kỳ quay lại mua sắm\n(không tính đơn đầu tiên của mỗi khách)")
        truc.set_xlabel("Số ngày kể từ đơn hàng trước")
        truc.set_ylabel("Số đơn hàng")
        truc.legend(loc="upper right")
        return hinh


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do ket qua va ghi tep anh vao thu muc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        thu_muc_ra: thu muc ghi tep anh; chi thu muc nay duoc ghi.

    Tra ve:
        Danh sach duong dan cac tep anh da ghi.

    Ngoai le:
        ThieuCotError: khi thieu cot can thiet.
        DuLieuRongError: khi df rong hoac khong du du lieu de ve.
        MienGiaTriError: khi thu, gio hoac so ngay nam ngoai mien cho phep.
    """
    return VeBieuDo().ve(df, Path(thu_muc_ra))


if __name__ == "__main__":
    tep_vao = sys.argv[1] if len(sys.argv) > 1 else "instacart_sach_c.csv"
    thu_muc = sys.argv[2] if len(sys.argv) > 2 else "ket_qua"
    for p in ve_bieu_do(pd.read_csv(tep_vao), thu_muc):
        print("Da ghi:", p)
