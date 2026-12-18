"""Lop va ham ve bieu do: moi bieu do tra loi mot phan cua cau hoi phan tich."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from .cau_hinh import CauHinh
from .lop_co_so import CauHinhError, DuLieuRongError, KiemTraBang
from .phan_tich import PhanTich

DPI_TOI_THIEU = 150
MAU_CHINH = "#3b7dd8"
MAU_NHAN_MANH = "#d9534f"
MAU_PHU = "#5aa469"


class VeBieuDo:
    """Ve cac bieu do ket qua tu bang sach va luu thanh tep anh."""

    TEN_HINH = ("h1_nhu_cau_theo_gio", "h2_ty_le_mua_lai_theo_nganh",
                "h3_bien_dong_theo_thu", "h4_chu_ky_mua_lai")

    def __init__(self, cau_hinh: CauHinh, phan_tich: PhanTich) -> None:
        """Tao bo ve; dung PhanTich de lay so lieu tong hop.

        Tham so:
            cau_hinh: cau hinh cua du an (muc bieu_do, phan_tich, lam_sach, cot).
            phan_tich: doi tuong tong hop so lieu.

        Tra ve:
            Khong co.

        Ngoai le:
            CauHinhError: khi dpi nho hon 150 hoac so ten thu khong khop mien ngay.
        """
        self._cau_hinh = cau_hinh
        self._phan_tich = phan_tich
        self._cot = cau_hinh["cot"]
        self._tham_so = cau_hinh["bieu_do"]
        self._mien = cau_hinh["lam_sach"]["mien_gia_tri"]
        self._ten_thu = list(self._tham_so["ten_thu"])
        thap, cao = self._mien["thu_trong_tuan"]
        if self._tham_so["dpi"] < DPI_TOI_THIEU:
            raise CauHinhError(f"bieu_do.dpi phai tu {DPI_TOI_THIEU} tro len")
        if len(self._ten_thu) != cao - thap + 1:
            raise CauHinhError("bieu_do.ten_thu phai co dung so phan tu cua mien thu_trong_tuan")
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
            DuLieuRongError: khi df rong, khong nganh hang nao du luot mua, hoac khong don
                nao co so ngay tu lan truoc.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
            MienGiaTriError: khi thu, gio, so ngay hoac mua_lai nam ngoai mien cho phep.
        """
        bang_nganh = self._phan_tich.bang_nhom_hang(df)
        mua_lai_thap, mua_lai_cao = self._mien["mua_lai"]
        KiemTraBang.yeu_cau_mien(df, self._cot["mua_lai"], mua_lai_thap, mua_lai_cao)
        du_dieu_kien = bang_nganh[bang_nganh["so_dong"]
                                  >= self._cau_hinh["phan_tich"]["so_luot_mua_toi_thieu"]]
        if du_dieu_kien.empty:
            raise DuLieuRongError("Khong nganh hang nao du so luot mua toi thieu de ve")
        ma_tran = self._phan_tich.ma_tran_nhu_cau(df)
        cac_hinh = [self._ve_nhu_cau_theo_gio(ma_tran),
                    self._ve_ty_le_mua_lai(du_dieu_kien, float(df[self._cot["mua_lai"]].mean())),
                    self._ve_bien_dong_theo_thu(df, du_dieu_kien),
                    self._ve_chu_ky_mua_lai(df)]
        thu_muc_ra = Path(thu_muc_ra)
        thu_muc_ra.mkdir(parents=True, exist_ok=True)
        duong_dan = []
        for ten, hinh in zip(self.TEN_HINH, cac_hinh):
            dich = thu_muc_ra / f"{ten}.{self._tham_so['dinh_dang']}"
            hinh.savefig(dich, dpi=self._tham_so["dpi"])
            duong_dan.append(dich)
        return duong_dan

    def _tao_hinh(self) -> Figure:
        """Tao khung hinh theo kich thuoc trong cau hinh (khong dung pyplot)."""
        return Figure(figsize=tuple(self._tham_so["kich_thuoc"]), layout="constrained")

    def _nhan_thu(self, thu: int) -> str:
        """Ten thu trong tuan ung voi ma thu."""
        return self._ten_thu[int(thu) - self._thap_thu]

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
        truc.set_ylabel(f"Thứ trong tuần (quy ước mã 0 = {self._ten_thu[0]})")
        truc.legend(loc="lower right")
        return hinh

    def _ve_ty_le_mua_lai(self, du_dieu_kien: pd.DataFrame, ty_le_chung: float) -> Figure:
        """Cot ngang ty le mua lai cua cac nganh hang nhieu luot mua nhat, truc bat dau tu 0."""
        nganh = self._cot["nganh_hang"]
        top = du_dieu_kien.nlargest(self._cau_hinh["phan_tich"]["top_n"], "so_dong")
        top = top.sort_values("ty_le_mua_lai")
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
        nganh, thu = self._cot["nganh_hang"], self._cot["thu_trong_tuan"]
        he_so = du_dieu_kien.set_index(nganh)["he_so_bien_thien"]
        dem = self._phan_tich.tong_hop(df, [nganh, thu])
        cac_ngay = list(range(self._thap_thu, self._thap_thu + len(self._ten_thu)))

        def ty_trong(so_dong: pd.Series) -> pd.Series:
            theo_thu = so_dong.reindex(cac_ngay, fill_value=0)
            return theo_thu / theo_thu.sum() * 100

        duong = {}
        for ten, mo_ta in ((he_so.idxmax(), "biến động nhất"), (he_so.idxmin(), "ổn định nhất")):
            nhan = f"{ten} ({mo_ta}, hệ số biến thiên = {he_so[ten]:.2f})"
            duong[nhan] = ty_trong(dem[dem[nganh] == ten].set_index(thu)["so_dong"])
        duong["Tất cả ngành"] = ty_trong(dem.groupby(thu)["so_dong"].sum())
        hinh = self._tao_hinh()
        truc = hinh.subplots()
        for (nhan, chuoi), mau in zip(duong.items(), (MAU_NHAN_MANH, MAU_PHU, "gray")):
            truc.plot(self._ten_thu, chuoi.to_numpy(), marker="o", color=mau, label=nhan)
        truc.set_ylim(bottom=0)
        truc.set_title("Phân bố nhu cầu theo thứ trong tuần: ngành biến động nhất và ổn định nhất")
        truc.set_xlabel("Thứ trong tuần")
        truc.set_ylabel("Tỷ trọng sản phẩm bán ra trong tuần (%)")
        truc.legend(loc="lower right")
        return hinh

    def _ve_chu_ky_mua_lai(self, df: pd.DataFrame) -> Figure:
        """Phan bo so ngay giua hai don lien tiep cua mot khach (moi don tinh mot lan)."""
        so_ngay, ma_don = self._cot["so_ngay_tu_lan_truoc"], self._cot["ma_don"]
        thap, cao = self._mien["so_ngay_tu_lan_truoc"]
        KiemTraBang.yeu_cau_mien(df, so_ngay, thap, cao)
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
        CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        MienGiaTriError: khi thu, gio hoac so ngay nam ngoai mien cho phep.
    """
    cau_hinh = CauHinh.tu_tep()
    return VeBieuDo(cau_hinh, PhanTich(cau_hinh)).ve(df, Path(thu_muc_ra))