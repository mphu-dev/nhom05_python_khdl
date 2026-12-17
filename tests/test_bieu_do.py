"""Ve 4 bieu do tu bang Instacart da lam sach (cac cot nhu instacart_sach_c.csv)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

DPI = 150
KICH_THUOC = (10, 6)
DINH_DANG = "png"
MAU_CHINH = "#3b7dd8"
MAU_NHAN_MANH = "#d9534f"
MAU_PHU = "#5aa469"

# Ma thu 0 ung voi ten dau tien; sua neu quy uoc cua ban khac.
TEN_THU = ("Chủ nhật", "Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy")
SO_NGAY_TOI_DA = 30
NGANH = "department"


class DuLieuRongError(ValueError):
    """Du lieu khong du de ve."""


class VeBieuDo:
    """Ve cac bieu do ket qua tu bang sach va luu thanh tep anh."""

    TEN_HINH = ("h1_nhu_cau_theo_gio", "h2_ty_le_mua_lai_theo_nganh",
                "h3_bien_dong_theo_thu", "h4_chu_ky_mua_lai")

    def __init__(self, top_n: int = 10, toi_thieu: int = 100) -> None:
        """Tao bo ve.

        Tham so:
            top_n: so nganh hang hien thi o h2.
            toi_thieu: so dong toi thieu de mot nganh hang duoc xet o h2 va h3.
        """
        self._top_n = top_n
        self._toi_thieu = toi_thieu

    def ve(self, df: pd.DataFrame, thu_muc_ra: Path) -> list[Path]:
        """Ve toan bo bieu do; chi ghi tep sau khi tat ca hinh da dung xong.

        Tham so:
            df: bang phang da lam sach (order_dow, order_hour_of_day, reordered,
                department, days_since_prior_order, order_id).
            thu_muc_ra: thu muc ghi tep anh (tao neu chua co).

        Tra ve:
            Danh sach duong dan cac tep da ghi, theo thu tu h1, h2, h3, h4.

        Ngoai le:
            DuLieuRongError: khi df rong, khong nganh hang nao du luot mua, hoac khong
                don nao co so ngay tu lan truoc.
        """
        if df.empty:
            raise DuLieuRongError("Bang du lieu rong")
        theo_thu = (df.groupby([NGANH, "order_dow"]).size().unstack(fill_value=0)
                    .reindex(columns=range(7), fill_value=0))
        bang = df.groupby(NGANH).agg(so_dong=("order_id", "size"),
                                     ty_le_mua_lai=("reordered", "mean"))
        bang["he_so_bien_thien"] = theo_thu.std(axis=1, ddof=0) / theo_thu.mean(axis=1)
        du = bang[bang["so_dong"] >= self._toi_thieu]
        if du.empty:
            raise DuLieuRongError(f"Khong nganh hang nao co tu {self._toi_thieu} dong tro len")
        cac_hinh = [self._ve_nhu_cau_theo_gio(df),
                    self._ve_ty_le_mua_lai(du, float(df["reordered"].mean())),
                    self._ve_bien_dong_theo_thu(theo_thu, du),
                    self._ve_chu_ky_mua_lai(df)]
        thu_muc_ra = Path(thu_muc_ra)
        thu_muc_ra.mkdir(parents=True, exist_ok=True)
        duong_dan = []
        for ten, hinh in zip(self.TEN_HINH, cac_hinh):
            dich = thu_muc_ra / f"{ten}.{DINH_DANG}"
            hinh.savefig(dich, dpi=DPI)
            duong_dan.append(dich)
        return duong_dan

    @staticmethod
    def _tao_hinh() -> Figure:
        """Tao khung hinh (khong dung pyplot)."""
        return Figure(figsize=KICH_THUOC, layout="constrained")

    def _ve_nhu_cau_theo_gio(self, df: pd.DataFrame) -> Figure:
        """Ban do nhiet so san pham ban ra theo thu va gio: nhu cau tap trung khi nao."""
        ma_tran = (pd.crosstab(df["order_dow"], df["order_hour_of_day"])
                   .reindex(index=range(7), columns=range(24), fill_value=0))
        gia_tri = ma_tran.to_numpy()
        hinh = self._tao_hinh()
        truc = hinh.subplots()
        anh = truc.imshow(gia_tri, aspect="auto", cmap="YlOrRd")
        truc.set_yticks(range(7), labels=list(TEN_THU))
        truc.set_xticks(range(24), labels=[str(g) for g in range(24)])
        hang, cot = np.unravel_index(gia_tri.argmax(), gia_tri.shape)
        truc.plot(cot, hang, marker="o", color="black", linestyle="none", label="Khung cao điểm")
        hinh.colorbar(anh, ax=truc, label="Số sản phẩm bán ra")
        truc.set_title("Nhu cầu mua sắm theo thứ trong tuần và giờ trong ngày")
        truc.set_xlabel("Giờ đặt hàng (giờ)")
        truc.set_ylabel(f"Thứ trong tuần (quy ước mã 0 = {TEN_THU[0]})")
        truc.legend(loc="lower right")
        return hinh

    def _ve_ty_le_mua_lai(self, du: pd.DataFrame, ty_le_chung: float) -> Figure:
        """Cot ngang ty le mua lai cua cac nganh hang nhieu luot mua nhat, truc bat dau tu 0."""
        top = du.nlargest(self._top_n, "so_dong").sort_values("ty_le_mua_lai")
        hinh = self._tao_hinh()
        truc = hinh.subplots()
        cot = truc.barh(top.index.astype(str), top["ty_le_mua_lai"] * 100, color=MAU_CHINH,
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

    def _ve_bien_dong_theo_thu(self, theo_thu: pd.DataFrame, du: pd.DataFrame) -> Figure:
        """Duong ty trong san luong theo thu: nganh bien dong nhat, on dinh nhat, ca thi truong."""
        he_so = du["he_so_bien_thien"].dropna()
        if he_so.empty:
            raise DuLieuRongError("Khong tinh duoc he so bien thien cho nganh hang nao")
        duong = {}
        for ten, mo_ta in ((he_so.idxmax(), "biến động nhất"), (he_so.idxmin(), "ổn định nhất")):
            nhan = f"{ten} ({mo_ta}, hệ số biến thiên = {he_so[ten]:.2f})"
            duong[nhan] = theo_thu.loc[ten] / theo_thu.loc[ten].sum() * 100
        tong = theo_thu.sum()
        duong["Tất cả ngành"] = tong / tong.sum() * 100
        hinh = self._tao_hinh()
        truc = hinh.subplots()
        for (nhan, chuoi), mau in zip(duong.items(), (MAU_NHAN_MANH, MAU_PHU, "gray")):
            truc.plot(list(TEN_THU), chuoi.to_numpy(), marker="o", color=mau, label=nhan)
        truc.set_ylim(bottom=0)
        truc.set_title("Phân bố nhu cầu theo thứ trong tuần: ngành biến động nhất và ổn định nhất")
        truc.set_xlabel("Thứ trong tuần")
        truc.set_ylabel("Tỷ trọng sản phẩm bán ra trong tuần (%)")
        hinh.legend(loc="outside lower center")
        return hinh

    def _ve_chu_ky_mua_lai(self, df: pd.DataFrame) -> Figure:
        """Phan bo so ngay giua hai don lien tiep cua mot khach (moi don tinh mot lan)."""
        theo_don = df.drop_duplicates(subset=["order_id"])["days_since_prior_order"].dropna()
        if theo_don.empty:
            raise DuLieuRongError("Khong don hang nao co so ngay tu lan truoc")
        dem = (theo_don.round().astype(int).value_counts()
               .reindex(range(SO_NGAY_TOI_DA + 1), fill_value=0))
        hinh = self._tao_hinh()
        truc = hinh.subplots()
        truc.bar(dem.index[:-1], dem.to_numpy()[:-1], color=MAU_CHINH,
                 label=f"Từ 0 đến {SO_NGAY_TOI_DA - 1} ngày")
        truc.bar(dem.index[-1:], dem.to_numpy()[-1:], color=MAU_NHAN_MANH,
                 label=f"{SO_NGAY_TOI_DA} ngày trở lên (dữ liệu bị chặn ở {SO_NGAY_TOI_DA})")
        truc.ticklabel_format(axis="y", style="plain")
        truc.yaxis.set_major_locator(MaxNLocator(integer=True))
        truc.set_title("Chu kỳ quay lại mua sắm\n(không tính đơn đầu tiên của mỗi khách)")
        truc.set_xlabel("Số ngày kể từ đơn hàng trước")
        truc.set_ylabel("Số đơn hàng")
        hinh.legend(loc="outside lower center", ncols=2)
        return hinh


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path, top_n: int = 10,
               toi_thieu: int = 100) -> list[Path]:
    """Ve cac bieu do ket qua va ghi tep anh vao thu muc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        thu_muc_ra: thu muc ghi tep anh; chi thu muc nay duoc ghi.
        top_n: so nganh hang hien thi o h2.
        toi_thieu: so dong toi thieu de mot nganh hang duoc xet.

    Tra ve:
        Danh sach duong dan cac tep anh da ghi.

    Ngoai le:
        DuLieuRongError: khi df rong hoac khong du du lieu de ve.
    """
    return VeBieuDo(top_n, toi_thieu).ve(df, Path(thu_muc_ra))
