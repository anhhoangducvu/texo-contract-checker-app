# -*- coding: utf-8 -*-
"""RÀ SOÁT KHÔNG DÙNG AI: bối cảnh, quét quy tắc, điều khoản bảo vệ, đối chiếu số liệu với mức của TEXO, văn bản viện dẫn.
Kết quả của ra_soat() và của lớp AI (trinh_ai.py) có cùng cấu trúc để dùng chung màn hình và báo cáo Word.
Người xây dựng: Hoàng Đức Vũ – Phòng Kỹ thuật, Công ty CP TEXO Tư vấn và Đầu tư."""
import datetime as dt
import re

from . import kho_phap_ly as KHO
from . import quy_tac as QT
from . import vai_tro as VT
from . import van_ban
from .quy_tac import CAM, DO, DOC_LAI, THU_TU, XANH

CONG, TU, CHUA_RO = "Vốn đầu tư công, vốn nhà nước, PPP", "Vốn tư nhân, FDI", "Chưa xác định"
# Quy tắc nói về nghĩa vụ của tư vấn: nằm trong mục nghĩa vụ của Bên A thì không phải rủi ro
VIEC_CUA_B = {"phe_duyet", "lap_ho_so", "to_chuc_nt", "viec_cdt", "tham_tra_tk", "kiem_dinh", "bt_toan_bo", "hoan_tra", "lien_doi", "vuot_tmdt",
              "mo_pham_vi", "giam_sat_bh", "dao_chung_minh", "indemnify", "khong_giam_tn", "sau_thanh_ly", "ngoai_gio"}
_RX_A, _RX_B = re.compile(QT._A, re.I), re.compile(QT._B, re.I)
_SO_DAU = re.compile(r"^\W*(\d{1,2}(?:[.,]\d{1,2})*[.)]?|[a-zđ][.)]|\([a-z0-9]{1,3}\)|[-–•+*])\s+", re.I)


def tach_cau(doan):
    """Tách câu, bỏ số thứ tự đầu dòng, đổi dấu chấm thập phân để mẫu câu không bị ngắt; ghi nhận câu thuộc mục của Bên A hay Bên B."""
    kq, muc, chu_the, cap = [], None, "", 0
    for d in doan:
        t = d["text"]
        so = re.match(r"^\W*(\d{1,2}(?:\.\d{1,2})*)[.)]?\s", t)
        bac = so[1].count(".") + 1 if so else None
        if d["muc"] != muc:
            muc, chu_the, cap = d["muc"], "", 0
        elif bac and cap and bac <= cap:
            chu_the, cap = "", 0
        if len(t) <= 140 and (d["tieu_de"] or so or t.endswith(":")):
            a, b = _RX_A.search(t), _RX_B.search(t)
            if re.search(r"nghĩa vụ|trách nhiệm|quyền|obligation|dut(y|ies)", t, re.I) and bool(a) != bool(b):
                chu_the, cap = ("A" if a else "B"), (0 if d["tieu_de"] else bac or 9)
            elif re.search(r"phạm vi|nội dung (công việc|dịch vụ)|nhiệm vụ|scope", t, re.I) and d["tieu_de"]:
                chu_the, cap = "B", 0
        for c in re.split(r"(?<=[.;!?])\s+(?=[A-ZĐÀ-Ỹ(\-–0-9])", t):
            goc = c.strip()
            s = _SO_DAU.sub("", re.sub(r"(?<=\d)\.(?=\d)", ",", goc))
            if len(s) < 6:
                continue
            if chu_the == "B" and not _RX_A.search(s) and not _RX_B.search(s) and not re.search("nhà thầu", s, re.I):
                s = "Bên B " + s
            kq.append(dict(s=s, goc=goc, vt=d["vt"], muc=d["muc"], chu_the=chu_the, tieu_de=d["tieu_de"]))
    return kq


# ------------------------------------------------------------------ bối cảnh
def _dem(rx, t):
    return len(re.findall(rx, t, re.I))


def boi_canh(hd):
    chu = "\n".join(d["text"] for d in hd["doan"])
    cong = _dem(r"vốn (đầu tư công|ngân sách|nhà nước)|ngân sách nhà nước|kho bạc nhà nước|\bppp\b|đối tác công tư", chu)
    tu = _dem(r"vốn (tự có|tư nhân|chủ sở hữu|vay thương mại|doanh nghiệp|đầu tư nước ngoài|của chủ đầu tư)|100% vốn|\bfdi\b|foreign invest|giấy chứng nhận đăng ký đầu tư", chu)
    von = CONG if cong > tu else TU if tu else CHUA_RO
    vi, en, zh = 0, 0, 0
    for d in hd["doan"]:
        t = d["text"]
        zh += bool(re.search(r"[\u4e00-\u9fff]{4,}", t))
        if re.search(r"[À-ỹ]", t):
            vi += 1
        if len(re.findall(r"\b(the|and|shall|of|party|contract|agreement|consultant|employer)\b", t, re.I)) >= 3:
            en += 1
    nn = [n for n, s in (("Tiếng Việt", vi), ("Tiếng Anh", en), ("Tiếng Trung", zh)) if s >= 3] or ["Tiếng Việt"]
    n_dieu = len({t["muc"] for t in hd["tieu_de"] if t["muc"].startswith("Điều")})
    n_pl = len({t["muc"] for t in hd["tieu_de"] if t["muc"].startswith("Phụ lục")})
    chung_rieng = bool(re.search(r"điều kiện chung", chu, re.I) and re.search(r"điều kiện (riêng|cụ thể)", chu, re.I)) or bool(re.search(r"general conditions", chu, re.I) and re.search(r"(particular|special|specific) conditions", chu, re.I))
    m = next((re.search(r"ngày\s*\S{1,6}\s*tháng\s*\S{1,6}\s*năm\s*(20\d\d)|(\d{1,2})[/.](\d{1,2})[/.](20\d\d)", d["text"], re.I) for d in hd["doan"][:25] if re.search(r"hôm nay|^\(?\s*[^.]{0,20}ngày\s*\S{1,6}\s*tháng", d["text"], re.I)), None)
    m2 = m and re.search(r"ngày\s*(\d{1,2})\s*tháng\s*(\d{1,2})\s*năm\s*(20\d\d)", m[0], re.I)
    truoc = bool(m2 and (int(m2[3]), int(m2[2])) < (2026, 7))
    return dict(von=von, ngon_ngu=nn, n_dieu=n_dieu, n_pl=n_pl, chung_rieng=chung_rieng, truoc_7_2026=truoc, vai_tro=VT.nhan_dien(hd["doan"]),
                ket_cau=(f"{n_dieu} điều" if n_dieu else "Không đánh số theo Điều") + (f", {n_pl} phụ lục" if n_pl else ", không thấy phụ lục") + (", có điều kiện chung và riêng" if chung_rieng else ""))


_THONG_TIN = [
    ("so_hd", "Số hợp đồng", r"^(?:hợp đồng\s*)?(?:số(?: hợp đồng)?|contract no\.?)\s*[:.]?\s*(?P<v>[^\s,;]*\d[^\s,;]*/[^\s,;]+)"),
    ("du_an", "Dự án, công trình", r"^\W*(?:tên )?(?:dự án|công trình|project)(?: name)?\s*[:–-]\s*(?P<v>.{6,200})"),
    ("goi_thau", "Gói thầu, công việc", r"^\W*(?:tên )?(?:gói thầu|hạng mục|công việc)(?: số)?\s*[:–-]\s*(?P<v>.{4,200})"),
    ("ben_a", "Chủ đầu tư (Bên A)", r"^\W*(?:bên a|chủ đầu tư|bên giao thầu|the employer|employer|client)[^:]{0,60}:\s*(?P<v>.{5,140})"),
    ("ben_b", "Đơn vị tư vấn (Bên B)", r"^\W*(?:bên b|nhà thầu tư vấn|bên nhận thầu|the consultant|consultant)[^:]{0,60}:\s*(?P<v>.{5,140})"),
    ("gia", "Giá trị hợp đồng", r"(?:giá (?:trị )?hợp đồng|contract price)[^\d]{0,120}(?P<v>\d{1,3}(?:[.,]\d{3}){2,}\s*(?:đồng|vnđ|vnd|usd)?)"),
    ("thoi_han", "Thời gian thực hiện", r"(?:thời gian thực hiện|thời hạn (?:thực hiện )?hợp đồng)[^\d]{0,80}(?P<v>\d{1,4}\s*(?:\([^)]{1,40}\)\s*)?(?:ngày|tháng|năm)[^.;]{0,60})"),
    ("loai", "Loại hợp đồng", r"(?P<v>hợp đồng (?:theo )?(?:trọn gói|đơn giá cố định|đơn giá điều chỉnh|thời gian|tỷ lệ phần trăm|chi phí cộng phí)|lump sum)"),
]


def thong_tin(hd):
    kq = {}
    for ma, _, rx in _THONG_TIN:
        for d in hd["doan"][:60] if ma not in ("gia", "thoi_han", "loai") else hd["doan"]:
            m = re.search(rx, d["text"], re.I)
            if m:
                kq[ma] = m["v"].strip(" .,;:|").strip()
                break
    if kq.get("loai"):
        kq["loai"] = kq["loai"][0].upper() + kq["loai"][1:].lower()
    return kq


TEN_TRUONG = {ma: ten for ma, ten, _ in _THONG_TIN}


# ------------------------------------------------------------------ căn cứ của bộ quy tắc luôn theo kho pháp lý
def _van_ban_trong(chu):
    return van_ban.build_catalog(van_ban.scan_document([{"loc": "", "text": chu}], "quy tắc")).values()


def can_cu_song(chu, kho):
    """Căn cứ trong quy tắc mà kho đã báo hết hiệu lực thì tự ghi chú văn bản thay thế, không chờ sửa mã nguồn."""
    if not chu:
        return chu
    them = []
    for c in _van_ban_trong(chu):
        v = KHO.tim(kho, c["symbol"], c["vtype"])
        # quy tắc chủ động nhắc văn bản cũ ("thay NĐ 13/2023/NĐ-CP") thì bỏ qua
        if KHO.tinh_trang(v) == KHO.HET and not re.search(r"(thay|trước đây)[^.;]{0,40}" + re.escape(c["symbol"]), chu, re.I):
            them.append(f"{c['symbol']} đã hết hiệu lực" + (f", nay là {', '.join(KHO.thay_the(v))}" if KHO.thay_the(v) else ""))
    return chu + (" [Theo kho pháp lý: " + "; ".join(them) + ".]" if them else "")


def kiem_tra_can_cu(kho):
    """Soát mọi văn bản mà bộ quy tắc viện dẫn. Trả (danh sách hết hiệu lực, danh sách kho chưa có) để người quản lý công cụ biết chỗ cần sửa."""
    chu = " ".join([r["can_cu"] for r in QT.RUI_RO] + [r["khong"] for r in QT.BAO_VE] + [x[4] for x in QT.CHU_DE.values()] + [v["can_cu"] for v in VT.VAI_TRO.values()])
    het, thieu = [], []
    for c in _van_ban_trong(chu):
        tt = KHO.tinh_trang(KHO.tim(kho, c["symbol"], c["vtype"]))
        if tt == KHO.HET and not re.search(r"thay[^.;]{0,20}" + re.escape(c["symbol"]), chu):
            het.append(c["display"])
        elif tt == KHO.THIEU:
            thieu.append(c["display"])
    return het, thieu


# Luật 27/2026/QH16 bãi bỏ Điều 301 Luật Thương mại từ ngày này; hợp đồng giao kết trước đó vẫn theo trần 8%
BO_TRAN_8 = dt.date(2028, 1, 1)


# ------------------------------------------------------------------ số liệu so với mức TEXO
def _so(s):
    return float(s.replace(",", "."))


def _vn(x):
    return f"{x:g}".replace(".", ",")


def _tien(s):
    m = re.sub(r"[^\d]", "", s or "")
    return int(m) if m and "usd" not in (s or "").lower() else None


def so_lieu(cau, von, gia):
    """So tạm ứng, bảo đảm, thời hạn thanh toán, phạt với pháp luật và vị thế đàm phán TEXO (du_lieu/tri_thuc/mau_TEXO_2026.md)."""
    kq = []

    def them(nd, c, hd, luat, de_nghi, toi_thieu, muc, cd, nhom="TM"):
        kq.append(dict(nd=nd, hd=hd, vt=c["vt"], trich=c["goc"][:260], luat=luat, de_nghi=de_nghi, toi_thieu=toi_thieu, muc=muc, cd=cd, nhom=nhom))

    def tim(rx, loc=None):
        for c in cau:
            if loc and re.search(loc, c["s"], re.I):
                continue
            m = re.search(rx, c["s"], re.I)
            if m:
                return c, m
        return None, None

    ty = _tien(gia)
    san = 15 if ty and ty > 10e9 else 20
    c, m = tim(r"tạm ứng[^.;%]{0,90}?(\d{1,2}(?:,\d+)?)\s*%|(\d{1,2}(?:,\d+)?)\s*%[^.;%]{0,60}tạm ứng|advance payment[^.;%]{0,60}?(\d{1,2})\s*%", r"thu hồi|khấu trừ tạm ứng|bảo lãnh")
    if c:
        x = _so(next(g for g in m.groups() if g))
        them("Tạm ứng", c, f"{_vn(x)}%", f"Tối thiểu {san}%, tối đa 30% (Điều 12 NĐ 210/2026/NĐ-CP)" if ty else "Tối thiểu 20% (đến 10 tỷ) hoặc 15% (trên 10 tỷ), tối đa 30%",
             "30%", f"{san}%" if ty else "20% hoặc 15% theo giá trị", XANH if x >= 30 else CAM if x >= san else DO, 7)
    c, m = tim(r"(?:bảo (?:đảm|lãnh) thực hiện hợp đồng|performance (?:security|bond))[^.;%]{0,140}?(\d{1,2}(?:,\d+)?)\s*%")
    if c:
        x = _so(m[1])
        them("Bảo đảm thực hiện", c, f"{_vn(x)}% giá hợp đồng", "2–10% (Điều 13 NĐ 210/2026/NĐ-CP)", "Không áp dụng", "2%", CAM if x <= 2 else DO, 9)
    c, m = tim(r"thanh toán[^.;]{0,140}?(?:trong (?:vòng|thời hạn)|chậm nhất|không quá)\s*(\d{1,3})\s*(?:\([^)]{1,30}\)\s*)?ngày( làm việc)?|within (\d{1,3})(?:\s*\([^)]{1,20}\))? (?:working |calendar )?days[^.;]{0,80}(?:invoice|payment)", r"\blãi\b|tạm ứng|quyết toán|thanh lý|tạm (dừng|ngừng)|chấm dứt")
    if c:
        n = int(m[1] or m[3])
        lv = bool(m[2]) or "working day" in c["s"].lower()
        qd = n if lv else round(n * 5 / 7)
        them("Thời hạn thanh toán", c, f"{n} ngày{' làm việc' if lv else ''}", "Theo thỏa thuận; chậm quá 28 ngày Bên B được tạm dừng (Điều 26, 28 NĐ 210/2026/NĐ-CP)", "7 ngày làm việc", "14 ngày làm việc",
             XANH if qd <= 7 else CAM if qd <= 14 else DO, 8)
    # phạt: mức theo ngày và tổng mức
    tran = 12 if von == CONG else 8
    luat = "Tối đa 12% phần vi phạm (khoản 3 Điều 86 Luật Xây dựng 135/2025/QH15)" if von == CONG else ("Luật Xây dựng không quy định trần; Điều 301 Luật Thương mại: 8% phần vi phạm khi hai bên là thương nhân (hợp đồng ký trước 01/01/2028)" if dt.date.today() < BO_TRAN_8 else "Không còn trần theo luật với hợp đồng ký từ 01/01/2028 (Luật 27/2026/QH16); phải ghi trần trong hợp đồng")
    c, m = tim(r"phạt[^.;%]{0,140}?(\d{1,2}(?:,\d+)?)\s*%\s*(?:/|một|mỗi|cho mỗi|mỗi một)?\s*(?:[^.;%]{0,60})?(?:/|mỗi|một|cho mỗi)\s*(?:một )?ngày|(\d,\d+)\s*%\s*(?:/|mỗi|một)\s*ngày", r"\blãi\b|" + QT._A + r"[^.;]{0,40}chậm")
    if c:
        x = _so(m[1] or m[2])
        them("Phạt chậm theo ngày", c, f"{_vn(x)}%/ngày", "Theo thỏa thuận", "0,02%/ngày sau 5 ngày ân hạn", "0,05%/ngày", XANH if x <= 0.02 else CAM if x <= 0.05 else DO, 16, "PL")
    muc_phat = []
    for c in cau:
        if re.search(r"\bphạt\b|penalt|liquidated", c["s"], re.I) and not re.search(r"\blãi\b", c["s"], re.I):
            for x in re.findall(r"(\d{1,3}(?:,\d+)?)\s*%(?!\s*(?:/|mỗi|một)\s*ngày)", c["s"]):
                if _so(x) >= 1:
                    muc_phat.append((_so(x), c))
    if muc_phat:
        x, c = max(muc_phat, key=lambda t: t[0])
        phan = bool(re.search(r"phần[^.;]{0,30}vi phạm|phần (việc |giá trị )?chậm|part in breach", c["s"], re.I))
        them("Mức phạt cao nhất", c, f"{_vn(x)}% " + ("phần vi phạm" if phan else "(không ghi tính trên phần vi phạm)"), luat, "5% phần vi phạm", f"{tran}% phần vi phạm",
             DO if x > tran or not phan else CAM if x > 5 else XANH, 16, "PL")
    c, m = tim(r"bảo mật[^.;]{0,160}?(\d{1,2})\s*(?:\([^)]{1,20}\)\s*)?(năm|tháng)")
    if c:
        th = int(m[1]) * (12 if m[2].lower() == "năm" else 1)
        them("Thời hạn bảo mật", c, f"{m[1]} {m[2]}", "Theo thỏa thuận", "24 tháng sau thanh lý", "36 tháng", XANH if th <= 24 else CAM if th <= 36 else DO, 15, "PL")
    return kq


def _phu_dinh(s, m):
    """Câu "Bên B không thẩm tra thiết kế" là câu bảo vệ, không phải rủi ro."""
    truoc = re.split(r"[,;]", s[:m.start()])[-1]
    return bool(re.search(r"(không|not)( (được|phải|có trách nhiệm|chịu trách nhiệm|be|have to))?( \w+){0,2} ?$", truoc, re.I)
                or re.search(r"không (được |phải )?(phê duyệt|thẩm tra|ký thay|thay mặt|tổ chức|thực hiện|lập|thu thập)", m[0], re.I))


# ------------------------------------------------------------------ rà soát chính
def ra_soat(hd, kho, chon_vai_tro=None, chon_von=None, truoc_7_2026=None):
    bc = boi_canh(hd)
    if chon_vai_tro is not None:
        bc["vai_tro"] = chon_vai_tro
    if chon_von:
        bc["von"] = chon_von
    if truoc_7_2026 is not None:
        bc["truoc_7_2026"] = truoc_7_2026
    vt = VT.thong_tin(bc["vai_tro"])
    dien = lambda s: re.sub(r"(^|[.:] )đơn vị", lambda m: m[1] + "Đơn vị", s.replace("{TV}", vt["nhan"]))
    cau, tt = tach_cau(hd["doan"]), thong_tin(hd)

    phat_hien = []
    for r in QT.RUI_RO:
        if bc["vai_tro"] and ((r["vt"] and not set(r["vt"]) & set(bc["vai_tro"])) or (r["tru"] and set(r["tru"]) & set(bc["vai_tro"]))):
            continue
        rx, bo, cho = re.compile(r["rx"], re.I), re.compile(r["bo"], re.I) if r["bo"] else None, []
        for c in cau:
            if c["tieu_de"] or (bo and bo.search(c["s"])) or not any(not (r["ma"] in VIEC_CUA_B and _phu_dinh(c["s"], m)) for m in rx.finditer(c["s"])):
                continue
            if c["chu_the"] == "A" and r["ma"] in VIEC_CUA_B and not _RX_B.search(c["s"]):
                continue
            cho.append(dict(vt=c["vt"], trich=c["goc"][:420]))
        if cho:
            phat_hien.append(dict(ma=r["ma"], cd=r["cd"], muc=r["muc"], nhom=r["nhom"], ten=dien(r["ten"]), cho=cho, van_de=dien(r["van_de"]), can_cu=r["can_cu"], de_xuat=dien(r["de_xuat"]), kieu="rui_ro"))

    co_loi = []
    for r in QT.BAO_VE:
        rx, bo = re.compile(r["rx"], re.I), re.compile(r["bo"], re.I) if r.get("bo") else None
        c = next((c for c in cau if rx.search(c["s"]) and not (bo and bo.search(c["s"]))), None)
        if c:
            co_loi.append(dict(ma=r["ma"], cd=r["cd"], vt=c["vt"], ten=r["ten"], nd=r["co"], trich=c["goc"][:420]))
        elif r["thieu"]:
            phat_hien.append(dict(ma="thieu_" + r["ma"], cd=r["cd"], muc=r["thieu"], nhom=r["nhom"], ten="Thiếu " + (r["ten"] if r["ten"].startswith("Tiếng Việt") else r["ten"][0].lower() + r["ten"][1:]), cho=[], van_de=r["khong"], can_cu="", de_xuat=r["de_xuat"], kieu="thieu"))

    sl = so_lieu(cau, bc["von"], tt.get("gia"))
    for s in sl:
        if s["muc"] == XANH:
            co_loi.append(dict(ma="so", cd=s["cd"], vt=s["vt"], ten=s["nd"], nd=f"{s['hd']}, đạt mức đề nghị của TEXO ({s['de_nghi']}).", trich=s["trich"]))
        else:
            duoi = "kém hơn mức tối thiểu" if s["muc"] == DO else "chưa đạt mức đề nghị"
            if s["nd"] == "Mức phạt cao nhất" and any(p["ma"] == "phat_tong_gt" for p in phat_hien):
                continue        # đã báo ở quy tắc phạt trên tổng giá trị
            phat_hien.append(dict(ma="so_lieu", cd=s["cd"], muc=s["muc"], nhom=s["nhom"], ten=f"{s['nd']}: {s['hd']}", cho=[dict(vt=s["vt"], trich=s["trich"])],
                                  van_de=f"Hợp đồng quy định {s['hd']}, {duoi} của TEXO.", can_cu=s["luat"] + ".", de_xuat=f"Đề nghị {s['de_nghi'][0].lower() + s['de_nghi'][1:]}; mức nhượng tối đa: {s['toi_thieu']}.", kieu="so"))

    # độ phủ 21 chủ đề
    chu_de = []
    for so, (ten, rx, thieu, van_de, de_xuat) in QT.CHU_DE.items():
        td = [t["muc"] for t in hd["tieu_de"] if re.search(rx, t["text"], re.I)]
        noi = list(dict.fromkeys(td)) or list(dict.fromkeys(c["muc"] for c in cau if re.search(rx, c["s"], re.I)))[:3]
        cua = sorted((p for p in phat_hien if p["cd"] == so), key=lambda p: THU_TU[p["muc"]])
        loi = [x for x in co_loi if x["cd"] == so]
        if not noi and not cua:
            chu_de.append(dict(so=so, ten=ten, vt="–", co=False, muc=thieu, van_de="Không có. " + dien(van_de), de_xuat=dien(de_xuat)))
            if thieu != XANH:
                phat_hien.append(dict(ma=f"thieu_cd{so}", cd=so, muc=thieu, nhom="PL", ten=f"Thiếu điều khoản về {ten[0].lower() + ten[1:]}", cho=[], van_de=dien(van_de), can_cu="", de_xuat=dien(de_xuat), kieu="thieu"))
            continue
        vts = list(dict.fromkeys([c["vt"] for p in cua for c in p["cho"]] + noi))
        chu_de.append(dict(so=so, ten=ten, vt=", ".join(vts[:5]) + ("…" if len(vts) > 5 else ""), co=bool(noi), muc=cua[0]["muc"] if cua else XANH if loi else DOC_LAI,
                           van_de="\n".join(f"{p['ten']}. {p['van_de']}" + (f" Căn cứ: {p['can_cu']}" if p["can_cu"] else "") for p in cua) or "Không thấy mẫu câu bất lợi điển hình." + (" Có lợi: " + "; ".join(x["ten"] for x in loi) + "." if loi else " Người rà soát đọc lại nội dung."),
                           de_xuat="\n".join(dict.fromkeys(p["de_xuat"] for p in cua)) or ("Giữ nguyên." if loi else "–")))
    for so, ten in ((23, "Bổ sung: dữ liệu cá nhân"), (24, "Bổ sung: thuế GTGT"), (25, "Bổ sung: điều khoản kiểu thông luật")):
        cua = sorted((p for p in phat_hien if p["cd"] == so), key=lambda p: THU_TU[p["muc"]])
        if cua:
            chu_de.append(dict(so=so, ten=ten, vt=", ".join(list(dict.fromkeys(c["vt"] for p in cua for c in p["cho"]))[:5]), co=True, muc=cua[0]["muc"],
                               van_de="\n".join(f"{p['ten']}. {p['van_de']} Căn cứ: {p['can_cu']}" for p in cua), de_xuat="\n".join(p["de_xuat"] for p in cua)))
    phat_hien.sort(key=lambda p: (THU_TU[p["muc"]], p["nhom"] != "PL", p["cd"]))

    # văn bản pháp luật hợp đồng viện dẫn, đối chiếu kho dùng chung
    occ = van_ban.scan_document([{"loc": d["vt"], "text": d["text"]} for d in hd["doan"]], hd["ten"])
    vb = sorted(van_ban.build_catalog(occ).values(), key=van_ban.sort_key)
    KHO.ghep(kho, vb)
    dan = []
    for c in vb:
        nhan, ghi, nguon = KHO.mo_ta(c)
        dan.append(dict(ten=c["display"], tt=c["hieu_luc"], nhan=nhan, ghi=ghi, nguon=nguon, vt=", ".join(list(dict.fromkeys(o["loc"] for o in c["occ"]))[:4]), sua="; ".join(c["flags"])))
    if not bc["truoc_7_2026"]:
        for x in phat_hien:
            x["can_cu"] = can_cu_song(x["can_cu"], kho)
    het = [v for v in dan if v["tt"] == KHO.HET]
    if het and not bc["truoc_7_2026"]:
        phat_hien.append(dict(ma="het_hl", cd=21, muc=CAM, nhom="PL", ten=f"Viện dẫn {len(het)} văn bản đã hết hiệu lực", cho=[dict(vt=v["vt"], trich=f"{v['ten']}: {v['ghi']}") for v in het],
                              van_de="Hợp đồng dẫn " + ", ".join(v["ten"] for v in het[:6]) + ("…" if len(het) > 6 else "") + f" (theo kho pháp lý cập nhật ngày {kho['ngay']}).", can_cu="",
                              de_xuat="Cập nhật phần căn cứ và các điều khoản dẫn chiếu sang văn bản thay thế.", kieu="rui_ro"))
        phat_hien.sort(key=lambda p: (THU_TU[p["muc"]], p["nhom"] != "PL", p["cd"]))

    ghi_chu = []
    if hd["ghi_chu"]:
        ghi_chu.append(f"Tệp còn {len(hd['ghi_chu'])} ghi chú (comment) chưa xử lý, cần chốt trước khi ký.")
    if bc["chung_rieng"]:
        ghi_chu.append("Hợp đồng có điều kiện chung và điều kiện riêng: phần riêng thay đổi phần chung, phải đọc cả hai.")
    if len(bc["ngon_ngu"]) > 1:
        ghi_chu.append("Hợp đồng có nhiều ngôn ngữ (" + ", ".join(bc["ngon_ngu"]).lower() + "): cần đối chiếu câu chữ giữa các bản.")
    if not bc["n_pl"] and re.search(r"phụ lục|appendix", " ".join(d["text"] for d in hd["doan"]), re.I):
        ghi_chu.append("Hợp đồng nhắc tới phụ lục nhưng tệp không có phụ lục. Phạm vi, giá, thanh toán thường nằm ở đó: phải đọc trước khi ký.")
    if set(bc["vai_tro"]) == {"QLDA", "TVGS"}:
        ghi_chu.append("Hợp đồng gộp QLDA và TVGS: tách phạm vi, giá, nhân sự, trần trách nhiệm từng phần; Giám đốc QLDA không kiêm Giám sát trưởng.")
    if bc["truoc_7_2026"]:
        ghi_chu.append("Hợp đồng ghi ngày trước 01/7/2026: căn cứ trong báo cáo viết theo quy định hiện hành, cần quy đổi về văn bản cũ khi viện dẫn (NĐ 06/2021/NĐ-CP, NĐ 37/2015/NĐ-CP, Luật Xây dựng 50/2014/QH13, mẫu TT 02/2023/TT-BXD).")
    ghi_chu += hd["canh_bao"]
    kq = dict(che_do="Bộ quy tắc", ten_tep=hd["ten"], bc=bc, vt=vt, tt=tt, phat_hien=phat_hien, co_loi=co_loi, chu_de=chu_de, so_lieu=sl, van_ban=dan, comment=hd["ghi_chu"], ghi_chu=ghi_chu, ngay_kho=kho["ngay"])
    kq["tom_tat"] = tom_tat(kq)
    return kq


def dem(kq):
    p = kq["phat_hien"]
    return dict(do=sum(x["muc"] == DO for x in p), cam=sum(x["muc"] == CAM for x in p), xanh=len(kq["co_loi"]), phu=sum(c["co"] for c in kq["chu_de"] if c["so"] <= 21),
                do_pl=sum(x["muc"] == DO and x["nhom"] == "PL" for x in p), do_tm=sum(x["muc"] == DO and x["nhom"] == "TM" for x in p))


def tom_tat(kq):
    n = dem(kq)
    do = sorted((p for p in kq["phat_hien"] if p["muc"] == DO), key=lambda p: not p["cho"])
    if not do:
        return "Không thấy điểm phải sửa theo bộ quy tắc. Người rà soát vẫn cần đọc lại các điều về phạm vi, thanh toán, phạt, chấm dứt."
    thuong = lambda t: t if re.match(r"QLDA|TVGS|Chủ đầu tư|Bên |Indemnify", t) else t[0].lower() + t[1:]
    loai = [f"{n[k]} điểm {t}" for k, t in (("do_pl", "pháp lý, vai trò"), ("do_tm", "thương mại")) if n[k]]
    return (f"Hợp đồng có {n['do']} điểm phải sửa trước khi ký" + (", gồm " + " và ".join(loai) if len(loai) > 1 else f", đều là điểm {loai[0].split('điểm ')[1]}") + ". "
            + "Nổi bật: " + "; ".join(thuong(p["ten"]) for p in do[:4]) + "."
            + (" Các điểm pháp lý phải sửa dù Lãnh đạo đã chấp nhận điều kiện thương mại." if n["do_pl"] else ""))
