# -*- coding: utf-8 -*-
"""Báo cáo Word rà soát hợp đồng theo chuẩn trình bày Phòng Kỹ thuật (cùng bố cục với skill texo-kiemtra-hopdong).
A4, lề trên 20, dưới 20, trái 30, phải 20 mm; bảng 21 chủ đề đặt trang ngang.
Người xây dựng: Hoàng Đức Vũ – Phòng Kỹ thuật, Công ty CP TEXO Tư vấn và Đầu tư."""
import io
import re
from datetime import datetime, timedelta, timezone

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Twips

from .phien_ban import PHIEN_BAN
from .quy_tac import CAM, DO, DOC_LAI, XANH
from .ra_soat import TEN_TRUONG, dem
from .xuat_word import luu_word

CONG_TY, PHONG = "CÔNG TY CỔ PHẦN TEXO TƯ VẤN VÀ ĐẦU TƯ", "PHÒNG KỸ THUẬT"
NGUOI_KY = "Hoàng Đức Vũ"
F, NAVY, XD = "Times New Roman", "1F3864", "2E5496"
RONG_DOC, RONG_NGANG = 9071, 14003
MUC = {DO: ("FDE4E1", "C00000", "Phải sửa"), CAM: ("FFF1DE", "C45911", "Nên sửa"), XANH: ("E4F3E6", "2E7D32", "Đạt"), DOC_LAI: ("F2F2F2", "595959", "Đọc lại")}
LOAI = {"PL": "Pháp lý", "TM": "Thương mại"}


def _run(p, t, co=11, dam=False, ng=False, mau=None, phong=F):
    r = p.add_run(t)
    r.font.name, r.font.size, r.font.bold, r.font.italic = phong, Pt(co), dam, ng
    rf = r._element.get_or_add_rPr().find(qn("w:rFonts"))
    for k in ("ascii", "hAnsi", "cs", "eastAsia"):
        rf.set(qn("w:" + k), phong)
    if mau:
        r.font.color.rgb = RGBColor.from_string(mau)
    return r


def _dat(p, can=None, truoc=0, sau=3, giu=False):
    p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(truoc), Pt(sau)
    p.paragraph_format.keep_with_next = giu
    if can is not None:
        p.alignment = can
    return p


def _doan(d, t="", can=None, truoc=0, sau=3, giu=False, **k):
    p = _dat(d.add_paragraph(), can, truoc, sau, giu)
    if t:
        _run(p, t, **k)
    return p


def _vien(el, ten, **canh):
    b = OxmlElement(ten)
    for c in ("top", "left", "bottom", "right", "insideH", "insideV"):
        if c in canh:
            e = OxmlElement("w:" + c)
            kieu, sz, mau = canh[c]
            for a, v in (("val", kieu), ("sz", str(sz)), ("space", "2" if ten == "w:pBdr" else "0"), ("color", mau)):
                e.set(qn("w:" + a), v)
            b.append(e)
    el.append(b)


def _nen(o, mau):
    s = OxmlElement("w:shd")
    for a, v in (("val", "clear"), ("color", "auto"), ("fill", mau)):
        s.set(qn("w:" + a), v)
    o._tc.get_or_add_tcPr().append(s)


def _bang(d, cot, vien=True):
    t = d.add_table(rows=0, cols=len(cot))
    t.autofit, t.alignment = False, WD_TABLE_ALIGNMENT.CENTER
    pr = t._tbl.tblPr
    for c in pr.findall(qn("w:tblW")):
        pr.remove(c)
    w = OxmlElement("w:tblW"); w.set(qn("w:w"), str(sum(cot))); w.set(qn("w:type"), "dxa"); pr.append(w)
    m = ("single", 4, "A6A6A6") if vien else ("nil", 0, "auto")
    _vien(pr, "w:tblBorders", **{c: m for c in ("top", "left", "bottom", "right", "insideH", "insideV")})
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); pr.append(lay)
    le = OxmlElement("w:tblCellMar")
    for c, v in (("top", 35), ("left", 85), ("bottom", 35), ("right", 85)):
        e = OxmlElement("w:" + c); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa"); le.append(e)
    pr.append(le)
    for g, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), cot):
        g.set(qn("w:w"), str(w))
    t._cot = cot
    return t


def _hang(t, lap=False, giu=True):
    h = t.add_row()
    pr = h._tr.get_or_add_trPr()
    if giu:
        pr.append(OxmlElement("w:cantSplit"))
    if lap:
        pr.append(OxmlElement("w:tblHeader"))
    for o, w in zip(h.cells, t._cot):
        o.width = Twips(w)
    return h.cells


def _o(o, t, co=9.5, nen=None, can=None, giua=False, **k):
    for i, dong in enumerate(str(t).split("\n")):
        p = o.paragraphs[0] if i == 0 else o.add_paragraph()
        _dat(p, can, sau=1)
        _run(p, dong, co, **k)
    if nen:
        _nen(o, nen)
    if giua:
        o.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def _dau_bang(t, ten, co=10):
    for o, x in zip(_hang(t, lap=True), ten):
        _o(o, x, co, nen=XD, can=AL.CENTER, giua=True, dam=True, mau="FFFFFF")


def _o_muc(o, m, nhan=None, co=9):
    nen, mau, chu = MUC[m]
    p = _dat(o.paragraphs[0], AL.CENTER, sau=0)
    _run(p, m + " ", co, phong="Segoe UI Emoji")
    _run(p, nhan or chu, co, dam=True, mau=mau)
    _nen(o, nen)
    o.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def _truong(p, lenh, co, mau):
    for loai in ("begin", None, "separate", "t", "end"):
        r = _run(p, "1" if loai == "t" else "", co, mau=mau)
        if loai is None:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = lenh; r._r.append(e)
        elif loai != "t":
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), loai); r._r.append(e)


def _khung(sec, rong, phu, chan):
    sec.header.is_linked_to_previous = sec.footer.is_linked_to_previous = False
    h = sec.header
    a = round(rong * 0.56)
    t = _bang_dau(h, [a, rong - a])
    t[0].paragraphs[0].text = ""
    _run(_dat(t[0].paragraphs[0], sau=0), CONG_TY, 9, dam=True, mau=NAVY)
    _run(_dat(t[0].add_paragraph(), sau=2), PHONG, 9, dam=True, mau=XD)
    _run(_dat(t[1].paragraphs[0], AL.RIGHT, sau=0), "BÁO CÁO RÀ SOÁT PHÁP LÝ HỢP ĐỒNG", 9, dam=True, mau=NAVY)
    _run(_dat(t[1].add_paragraph(), AL.RIGHT, sau=2), phu, 7.5, ng=True, mau="595959")
    p0 = h.paragraphs[0]
    h._element.append(p0._p)         # Word bắt buộc có một đoạn sau bảng
    _run(_dat(p0, sau=0), "", 4)
    p = _dat(sec.footer.paragraphs[0], AL.CENTER, sau=0)
    _vien(p._p.get_or_add_pPr(), "w:pBdr", top=("single", 4, "BFBFBF"))
    _run(p, chan + " · Trang ", 8.5, mau="595959")
    _truong(p, "PAGE", 8.5, "595959")
    _run(p, " / ", 8.5, mau="595959")
    _truong(p, "NUMPAGES", 8.5, "595959")


def _bang_dau(h, cot):
    t = h.add_table(rows=1, cols=2, width=Twips(sum(cot)))
    t.autofit = False
    pr = t._tbl.tblPr
    _vien(pr, "w:tblBorders", bottom=("single", 12, XD))
    for g, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), cot):
        g.set(qn("w:w"), str(w))
    for o, w in zip(t.rows[0].cells, cot):
        o.width = Twips(w)
    return t.rows[0].cells


def _h1(d, t):
    p = _doan(d, t, truoc=10, sau=6, giu=True, co=14, dam=True, mau=NAVY)
    _vien(p._p.get_or_add_pPr(), "w:pBdr", bottom=("single", 8, XD))


def _h2(d, t):
    _doan(d, t, truoc=8, sau=4, giu=True, co=12.5, dam=True, mau=XD)


def _gon(s, n):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"


def _sap_xep_pr(doc):
    """Đưa phần tử con của tblPr, tcPr, pPr về đúng thứ tự lược đồ Word để file mở không báo lỗi."""
    thu_tu = {
        "tblPr": ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize", "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook"],
        "tcPr": ["cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd", "noWrap", "tcMar", "textDirection", "tcFitText", "vAlign", "hideMark"],
        "pPr": ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl", "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens", "spacing", "ind", "contextualSpacing", "jc", "rPr", "sectPr"]}
    for part in doc.part.package.iter_parts():
        el = getattr(part, "element", None)
        if el is None:
            continue
        for ten, ds in thu_tu.items():
            for e in el.iter(qn("w:" + ten)):
                da = {}
                for c in list(e):       # phần tử lặp (tblLayout, tblBorders…): giữ cái sau
                    da[c.tag] = c
                    e.remove(c)
                for c in sorted(da.values(), key=lambda c: ds.index(c.tag.split("}")[1]) if c.tag.split("}")[1] in ds else 99):
                    e.append(c)


def lap(kq, tt=None, nguoi_ra_soat="", bat_dau=None):
    """Trả bytes tệp .docx. tt: thông tin hợp đồng đã được người dùng sửa."""
    tt = tt or kq["tt"]
    vn = timezone(timedelta(hours=7))
    nay = datetime.now(vn)
    gio = f"{(bat_dau or nay).astimezone(vn):%H:%M} – {nay:%H:%M} ngày {nay:%d/%m/%Y}"
    n = dem(kq)
    ph, bc = kq["phat_hien"], kq["bc"]
    do, cam = [p for p in ph if p["muc"] == DO], [p for p in ph if p["muc"] == CAM]
    vt_cua = lambda p: ", ".join(dict.fromkeys(c["vt"] for c in p["cho"][:4])) or "Không có trong HĐ"

    d = Document()
    d.styles["Normal"].font.name, d.styles["Normal"].font.size = F, Pt(11)
    s = d.sections[0]
    s.page_width, s.page_height = Twips(11906), Twips(16838)
    s.top_margin = s.bottom_margin = s.right_margin = Twips(1134)
    s.left_margin, s.header_distance, s.footer_distance = Twips(1701), Twips(425), Twips(425)
    so = tt.get("so_hd") or ""
    phu = _gon(tt.get("du_an") or tt.get("goi_thau") or kq["ten_tep"], max(18, 44 - len(so))) + (f" · {so}" if so else "")
    chan = f"Tài liệu nội bộ · Phòng Kỹ thuật · Kiểm tra: {gio}"
    _khung(s, RONG_DOC, phu, chan)

    # ---- I. Thông tin
    _doan(d, "BÁO CÁO RÀ SOÁT PHÁP LÝ HỢP ĐỒNG", AL.CENTER, truoc=4, sau=2, co=17, dam=True, mau=NAVY)
    _doan(d, f"{kq['vt']['ten']} – góc nhìn đơn vị tư vấn (Bên B)", AL.CENTER, sau=2, co=12, dam=True, mau=XD)
    if tt.get("du_an"):
        _doan(d, "Dự án " + _gon(tt["du_an"], 150) if not tt["du_an"].lower().startswith("dự án") else _gon(tt["du_an"], 150), AL.CENTER, sau=4, co=11.5, ng=True)
    _h1(d, "I. THÔNG TIN HỢP ĐỒNG")
    b = _bang(d, [2600, 6471])
    hang = [(TEN_TRUONG[k], tt.get(k) or "Chưa đọc được, cần bổ sung") for k in ("du_an", "ben_a", "ben_b", "so_hd", "goi_thau", "gia", "thoi_han", "loai")]
    hang += [("Vai trò tư vấn", kq["vt"]["ten"]), ("Nguồn vốn", bc["von"]), ("Ngôn ngữ, kết cấu", ", ".join(bc["ngon_ngu"]) + "; " + bc["ket_cau"]), ("Cách rà soát", kq["che_do"] + (f"; người rà soát: {nguoi_ra_soat}" if nguoi_ra_soat else ""))]
    for i, (a, v) in enumerate(hang):
        o = _hang(b)
        _o(o[0], a, 10.5, nen="D9E1F2", dam=True)
        _o(o[1], v, 10.5, nen="F7F9FC" if i % 2 else None)

    # ---- II. Tổng quan
    _h1(d, "II. TỔNG QUAN")
    b = _bang(d, [2268, 2268, 2268, 2267], vien=False)
    for o, (ic, v, ten, phu2, nen, mau) in zip(_hang(b), [
            (DO, n["do"], "Phải sửa", f"{n['do_pl']} pháp lý, {n['do_tm']} thương mại", "FDE4E1", "C00000"), (CAM, n["cam"], "Nên sửa", "điểm cần cải thiện", "FFF1DE", "C45911"),
            (XANH, n["xanh"], "Có lợi cần giữ", "điều khoản bảo vệ TEXO", "E4F3E6", "2E7D32"), ("", f"{n['phu']}/21", "Chủ đề có trong HĐ", "theo khung 21 chủ đề", "EAF0F7", NAVY)]):
        p = _dat(o.paragraphs[0], AL.CENTER, truoc=3, sau=0)
        if ic:
            _run(p, ic + " ", 15, phong="Segoe UI Emoji")
        _run(p, str(v), 21, dam=True, mau=mau)
        _run(_dat(o.add_paragraph(), AL.CENTER, sau=0), ten, 10, dam=True, mau=mau)
        _run(_dat(o.add_paragraph(), AL.CENTER, sau=3), phu2, 8.5, mau="595959")
        _nen(o, nen)
        _vien(o._tc.get_or_add_tcPr(), "w:tcBorders", top=("single", 24, mau), left=("single", 12, "FFFFFF"), right=("single", 12, "FFFFFF"))
    _doan(d, "Nhận định chung: " + kq["tom_tat"], truoc=6, sau=4, co=10.5, ng=True)

    _h2(d, "Điểm phải sửa trước khi ký")
    if do:
        b = _bang(d, [450, 2350, 3200, 3071])
        _dau_bang(b, ["#", "Điều khoản", "Hậu quả cho TEXO", "Đề xuất"])
        for i, p in enumerate(do):
            o = _hang(b)
            _o(o[0], i + 1, 9.5, nen="FDE4E1", can=AL.CENTER, dam=True, mau="C00000")
            _o(o[1], f"{p['ten']}", 9.5, nen="EAF0F7", dam=True)
            _run(_dat(o[1].add_paragraph(), sau=1), f"{vt_cua(p)} · {LOAI[p['nhom']]}", 8.5, mau="595959")
            _o(o[2], p["van_de"], 9.5)
            _o(o[3], p["de_xuat"], 9.5, nen="F7F9FC" if i % 2 else None)
    else:
        _doan(d, "Không có.", sau=4)

    if kq["so_lieu"]:
        _h2(d, "Số liệu so với pháp luật và mức của TEXO")
        b = _bang(d, [1350, 1750, 2250, 1200, 1121, 1400])
        _dau_bang(b, ["Nội dung", "Hợp đồng", "Pháp luật", "TEXO đề nghị", "Mức nhượng", "Đánh giá"], 9.5)
        for x in kq["so_lieu"]:
            o = _hang(b)
            _o(o[0], x["nd"], 9, nen="EAF0F7", dam=True)
            _o(o[1], f"{x['hd']}\n{x['vt']}", 9)
            for k, c in ((2, "luat"), (3, "de_nghi"), (4, "toi_thieu")):
                _o(o[k], x[c], 9)
            _o_muc(o[5], x["muc"], co=8.5)

    if kq["co_loi"]:
        _h2(d, "Điều khoản có lợi cần giữ")
        b = _bang(d, [450, 1700, 5671, 1250])
        _dau_bang(b, ["#", "Vị trí", "Nội dung", "Mức độ"])
        for i, x in enumerate(kq["co_loi"]):
            o = _hang(b)
            _o(o[0], i + 1, can=AL.CENTER)
            _o(o[1], x["vt"], nen="EAF0F7", dam=True)
            _o(o[2], f"{x['ten']}. {x['nd']}", nen="F7F9FC" if i % 2 else None)
            _o_muc(o[3], XANH, "Cần giữ")

    # ---- III. 21 chủ đề (trang ngang)
    s2 = d.add_section(WD_SECTION.NEW_PAGE)
    s2.orientation, s2.page_width, s2.page_height = WD_ORIENT.LANDSCAPE, Twips(16838), Twips(11906)
    s2.left_margin, s2.right_margin, s2.top_margin, s2.bottom_margin = Twips(1701), Twips(1134), Twips(1134), Twips(1134)
    _khung(s2, RONG_NGANG, phu, chan)
    _h1(d, "III. PHÂN TÍCH CHI TIẾT THEO 21 CHỦ ĐỀ")
    _doan(d, "Đối chiếu Luật Xây dựng 135/2025/QH15; NĐ 207/2026, NĐ 210/2026, NĐ 212/2026, NĐ 217/2026; mẫu hợp đồng QĐ 1040/QĐ-BXD; Luật Thương mại 2005; Bộ luật Dân sự 2015 và vị thế đàm phán của TEXO.", sau=5, co=9.5, ng=True, mau="595959")
    b = _bang(d, [1950, 1500, 5500, 1350, 3703])
    _dau_bang(b, ["Chủ đề", "Vị trí", "Vấn đề, rủi ro và căn cứ", "Mức độ", "Đề xuất đàm phán, sửa đổi"], 9.5)
    for i, c in enumerate(kq["chu_de"]):
        o = _hang(b, giu=len(c["van_de"]) < 700)
        z = "F7F9FC" if i % 2 else None
        _o(o[0], (f"{c['so']}. " if c["so"] <= 21 else "") + c["ten"], 8.5, nen="EAF0F7", dam=True)
        _o(o[1], c["vt"], 8.5, can=AL.CENTER)
        _o(o[2], c["van_de"], 8.5, nen=z)
        _o_muc(o[3], c["muc"])
        _o(o[4], c["de_xuat"], 8.5, nen=z)

    # ---- IV. Đàm phán, văn bản, ghi chú (trang dọc)
    s3 = d.add_section(WD_SECTION.NEW_PAGE)
    s3.orientation, s3.page_width, s3.page_height = WD_ORIENT.PORTRAIT, Twips(11906), Twips(16838)
    _khung(s3, RONG_DOC, phu, chan)
    _h1(d, "IV. TRÍCH DẪN VÀ THỨ TỰ ĐÀM PHÁN")
    if not do + cam:
        _doan(d, "Không có điểm cần đàm phán theo cách rà soát này.", sau=5)
    else:
        _doan(d, "Điểm pháp lý phải sửa dù Lãnh đạo đã chấp nhận điều kiện thương mại. Điểm thương mại do Lãnh đạo quyết định.", sau=5, co=10, ng=True, mau="595959")
        b = _bang(d, [450, 5871, 1350, 1400])
        _dau_bang(b, ["#", "Nội dung và câu chữ trong hợp đồng", "Loại", "Mức độ"])
        for i, p in enumerate(do + cam):
            o = _hang(b)
            _o(o[0], i + 1, can=AL.CENTER)
            _o(o[1], p["ten"], dam=True)
            for c in p["cho"][:3]:
                q = _dat(o[1].add_paragraph(), sau=1)
                _run(q, c["vt"] + ": ", 9, dam=True, mau=XD)
                _run(q, "“" + _gon(c["trich"], 230) + "”" + ("" if p.get("kiem", True) else " (cần đối chiếu)"), 9, ng=True)
            if len(p["cho"]) > 3:
                _run(_dat(o[1].add_paragraph(), sau=1), f"Còn {len(p['cho']) - 3} chỗ khác: " + ", ".join(dict.fromkeys(c["vt"] for c in p["cho"][3:12])), 9, mau="595959")
            _o(o[2], LOAI[p["nhom"]], 9.5, can=AL.CENTER, giua=True, dam=True, nen="EAF0F7" if p["nhom"] == "PL" else "F2F2F2")
            _o_muc(o[3], p["muc"])

    if kq["van_ban"]:
        _h2(d, "Văn bản pháp luật hợp đồng viện dẫn")
        b = _bang(d, [2700, 1500, 1750, 3121])
        _dau_bang(b, ["Văn bản", "Vị trí", "Tình trạng", "Ghi chú"])
        for x in kq["van_ban"]:
            o = _hang(b)
            _o(o[0], x["ten"], 9, nen="EAF0F7", dam=True)
            _o(o[1], x["vt"], 9)
            p = _dat(o[2].paragraphs[0], sau=0)
            _run(p, x["nhan"][:1] + " ", 9, phong="Segoe UI Emoji")
            _run(p, x["nhan"][1:].strip(), 9)
            _o(o[3], ". ".join(t.rstrip(".") for t in (x["ghi"], x["sua"]) if t) or "–", 9)
        _doan(d, f"Tình trạng hiệu lực theo kho pháp lý dùng chung, cập nhật ngày {kq['ngay_kho']}.", truoc=3, sau=4, co=9, ng=True, mau="595959")
    if kq["comment"]:
        _h2(d, "Ghi chú (comment) còn trong tệp")
        for c in kq["comment"][:40]:
            _doan(d, f"- {c['nguoi']}{', ' + c['ngay'] if c['ngay'] else ''}: {_gon(c['text'], 300)}", sau=2, co=10)
    _h2(d, "Lưu ý khi sử dụng")
    for t in kq["ghi_chu"] + ["Báo cáo do công cụ lập để hỗ trợ đàm phán, có thể bỏ sót cách diễn đạt lạ hoặc báo nhầm. Người rà soát phải đọc lại trên hợp đồng gốc; báo cáo không thay ý kiến luật sư.",
                              "Trước khi gửi ý kiến cho Chủ đầu tư, kiểm tra lại hiệu lực văn bản bằng Công cụ Rà soát căn cứ pháp lý."]:
        _doan(d, "- " + t, sau=2, co=10.5)

    b = _bang(d, [4300, 4771], vien=False)
    _dat(d.paragraphs[-1], sau=12)
    o = _hang(b)
    _run(_dat(o[0].paragraphs[0], truoc=10, sau=1), "Nơi nhận:", 11, dam=True, ng=True)
    for t in ("- Ban Tổng Giám đốc (để b/c);", "- Đơn vị thực hiện HĐ (để t/h);", "- Lưu: P.KT."):
        _run(_dat(o[0].add_paragraph(), sau=0), t, 10)
    _run(_dat(o[1].paragraphs[0], AL.CENTER, truoc=10, sau=2), f"Hà Nội, ngày {nay:%d} tháng {nay:%m} năm {nay:%Y}", 11, ng=True)
    for t in ("TRƯỞNG PHÒNG", "KỸ THUẬT"):
        _run(_dat(o[1].add_paragraph(), AL.CENTER, sau=0), t, 12, dam=True)
    _run(_dat(o[1].add_paragraph(), AL.CENTER, sau=62), "(Ký, ghi rõ họ tên)", 10, ng=True)
    _run(_dat(o[1].add_paragraph(), AL.CENTER, sau=0), NGUOI_KY, 13, dam=True)
    _doan(d, f"Công cụ Rà soát hợp đồng tư vấn, bản {PHIEN_BAN}. Người xây dựng: Hoàng Đức Vũ", AL.RIGHT, truoc=8, sau=0, co=8, ng=True, mau="7F7F7F")

    _sap_xep_pr(d)
    for z in d.settings.element.findall(qn("w:zoom")):      # khuôn python-docx thiếu thuộc tính bắt buộc này
        z.set(qn("w:percent"), "100")
    ra = io.BytesIO()
    luu_word(d, ra)
    return ra.getvalue()
