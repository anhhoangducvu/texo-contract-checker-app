# -*- coding: utf-8 -*-
"""Đọc hợp đồng Word, PDF thành danh sách đoạn có vị trí (Điều, khoản, trang), kèm ghi chú và cảnh báo.
Đọc được: số điều đánh tự động của Word, bảng, khung chữ, bản có đánh dấu chỉnh sửa (lấy nội dung sau chỉnh sửa).
Người xây dựng: Hoàng Đức Vũ – Phòng Kỹ thuật, Công ty CP TEXO Tư vấn và Đầu tư.

doc(tên, bytes) → {"doan": [{"vt", "muc", "text", "trang"}], "tieu_de": [...], "ghi_chu": [...], "canh_bao": [...], "trang": n}
"""
import io
import re
import unicodedata
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"


def sach(s):
    s = unicodedata.normalize("NFC", s or "").replace("\u00a0", " ").replace("\u200b", "").replace("\ufeff", "")
    return re.sub(r"[ ]{2,}", " ", s).strip()


# ------------------------------------------------------------------ số tự động của Word
def _la_ma(n):
    kq = ""
    for v, c in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            kq, n = kq + c, n - v
    return kq


def _chu(n):
    kq = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        kq = chr(97 + r) + kq
    return kq


def _so(n, kieu):
    return {"upperRoman": _la_ma(n), "lowerRoman": _la_ma(n).lower(), "upperLetter": _chu(n).upper(), "lowerLetter": _chu(n),
            "decimalZero": f"{n:02d}"}.get(kieu, str(n))


class DanhSo:
    """Tính lại số thứ tự mà Word tự sinh, vì số này không nằm trong nội dung chữ của tệp."""

    def __init__(self, z):
        self.cap, self.num, self.kieu, self.dem = {}, {}, {}, {}
        if "word/numbering.xml" in z.namelist():
            goc = ET.fromstring(z.read("word/numbering.xml"))
            for a in goc.findall(W + "abstractNum"):
                self.cap[a.get(W + "abstractNumId")] = {l.get(W + "ilvl"): self._cap(l) for l in a.findall(W + "lvl")}
            for n in goc.findall(W + "num"):
                a = n.find(W + "abstractNumId")
                dat = {}
                for o in n.findall(W + "lvlOverride"):
                    s = o.find(W + "startOverride")
                    if s is not None:
                        dat[o.get(W + "ilvl")] = int(s.get(W + "val") or 1)
                self.num[n.get(W + "numId")] = (a.get(W + "val") if a is not None else None, dat)
        if "word/styles.xml" in z.namelist():
            for s in ET.fromstring(z.read("word/styles.xml")).findall(W + "style"):
                ten, cha, np = s.find(W + "name"), s.find(W + "basedOn"), s.find(f"{W}pPr/{W}numPr")
                self.kieu[s.get(W + "styleId")] = ((ten.get(W + "val") if ten is not None else ""), cha.get(W + "val") if cha is not None else None, np)

    @staticmethod
    def _cap(l):
        v = lambda t, m: (l.find(W + t).get(W + "val") if l.find(W + t) is not None else m)
        return {"dau": int(v("start", "1") or 1), "kieu": v("numFmt", "decimal"), "mau": v("lvlText", "") or "", "ps": v("pStyle", None)}

    def _numpr(self, p):
        np, st = p.find(f"{W}pPr/{W}numPr"), p.find(f"{W}pPr/{W}pStyle")
        sid = st.get(W + "val") if st is not None else None
        nid = lvl = None
        for nguon in [np] + self._theo_kieu(sid):
            if nguon is None:
                continue
            a, b = nguon.find(W + "numId"), nguon.find(W + "ilvl")
            nid = nid or (a.get(W + "val") if a is not None else None)
            lvl = lvl or (b.get(W + "val") if b is not None else None)
        if nid and lvl is None and sid:       # cấp số gắn với kiểu chữ
            a = self.num.get(nid, (None, {}))[0]
            lvl = next((k for k, c in self.cap.get(a, {}).items() if c["ps"] == sid), None)
        return nid, lvl or "0"

    def _theo_kieu(self, sid):
        ds, da = [], set()
        while sid in self.kieu and sid not in da:
            da.add(sid)
            ds.append(self.kieu[sid][2])
            sid = self.kieu[sid][1]
        return ds

    def ten_kieu(self, p):
        st = p.find(f"{W}pPr/{W}pStyle")
        return self.kieu.get(st.get(W + "val"), ("",))[0].lower() if st is not None else ""

    def nhan(self, p):
        nid, lvl = self._numpr(p)
        if not nid or nid == "0" or nid not in self.num:
            return ""
        a, dat = self.num[nid]
        cap = self.cap.get(a, {})
        if lvl not in cap:
            return ""
        d, i = self.dem.setdefault(a, {}), int(lvl)
        if lvl in dat and (nid, lvl) not in d:      # danh sách đánh lại từ đầu
            d[(nid, lvl)] = True
            d[i] = dat[lvl] - 1
        d[i] = d.get(i, cap[lvl]["dau"] - 1) + 1
        for k in [k for k in d if isinstance(k, int) and k > i]:
            del d[k]
        if cap[lvl]["kieu"] in ("bullet", "none"):
            return ""
        return re.sub(r"%(\d)", lambda m: _so(d.get(int(m[1]) - 1, cap.get(str(int(m[1]) - 1), {"dau": 1})["dau"]),
                                              cap.get(str(int(m[1]) - 1), {"kieu": "decimal"})["kieu"]), cap[lvl]["mau"]).strip()


# ------------------------------------------------------------------ Word
def _bo_trung(e):
    """Bỏ nhánh mc:Fallback, tức bản sao của khung chữ."""
    for c in list(e):
        if c.tag == MC + "Fallback":
            e.remove(c)
        else:
            _bo_trung(c)


def _chu_doan(p):
    kq = []

    def di(e):
        for c in e:
            if c.tag == W + "p":
                continue
            if c.tag == W + "t":
                kq.append(c.text or "")
            elif c.tag == W + "tab" and e.tag == W + "r":
                kq.append("\t")
            elif c.tag in (W + "br", W + "cr"):
                kq.append(" ")
            elif c.tag == W + "noBreakHyphen":
                kq.append("-")
            elif c.tag != W + "del":
                di(c)
    di(p)
    return "".join(kq)


def _doc_word(data):
    dong, ghi_chu, canh_bao = [], [], []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        so = DanhSo(z)
        than = ET.fromstring(z.read("word/document.xml")).find(W + "body")
        _bo_trung(than)
        if next(than.iter(W + "ins"), None) is not None or next(than.iter(W + "del"), None) is not None:
            canh_bao.append("Tệp còn đánh dấu chỉnh sửa (Track Changes). Công cụ đọc nội dung sau khi chấp nhận mọi chỉnh sửa; cần chốt bản sạch trước khi ký.")

        def them(p):
            chu, nhan = _chu_doan(p), so.nhan(p)
            if not sach(chu):
                return
            la_muc_luc = so.ten_kieu(p).startswith("toc") or bool(re.search(r"(\t|\.{4,})\s*\d{1,3}\s*$", chu))
            dong.append((sach((nhan + " " if nhan else "") + chu.replace("\t", " ")), None, la_muc_luc))

        def di(e):
            for c in e:
                if c.tag == W + "p":
                    them(c)
                    for con in c:           # khung chữ nằm trong đoạn
                        for k in con.iter(W + "txbxContent"):
                            di(k)
                elif c.tag == W + "tr":
                    o = c.findall(W + "tc")
                    doan = [[p for p in t.iter(W + "p") if sach(_chu_doan(p))] for t in o]
                    if len(o) > 1 and all(len(d) <= 1 for d in doan):    # hàng số liệu: ghép các ô thành một dòng
                        chu = [sach((so.nhan(d[0]) + " " + _chu_doan(d[0])).replace("\t", " ")) for d in doan if d]
                        if chu:
                            dong.append((" | ".join(chu), None, False))
                    else:
                        for t in o:
                            di(t)
                elif c.tag not in (W + "sectPr", W + "tblPr", W + "tblGrid"):
                    di(c)
        di(than)
        if "word/comments.xml" in z.namelist():
            for c in ET.fromstring(z.read("word/comments.xml")).findall(W + "comment"):
                chu = sach(" ".join(_chu_doan(p) for p in c.iter(W + "p")))
                if chu:
                    ghi_chu.append({"nguoi": c.get(W + "author") or "Không rõ", "ngay": (c.get(W + "date") or "")[:10], "text": chu})
    return dong, ghi_chu, canh_bao, None


# ------------------------------------------------------------------ PDF
_DAU_DOAN = re.compile(r"^(Bên [AB]\b|Đại diện|Địa chỉ|Mã số thuế|Căn cứ|Dự án|Gói thầu|Hạng mục|Hôm nay|Điều\s+\d+|Article\s+\d+|Clause\s+\d+|PHẦN|CHƯƠNG|PHỤ\s*LỤC|APPENDIX|\d{1,2}(\.\d{1,2}){0,3}[.)]?\s|[a-zđ]{1,2}[.)]\s|\([a-z0-9ivx]{1,4}\)\s|[-–•+*]\s)", re.I)


def _dong_pdf(trang):
    """Ghép từng ký tự theo vị trí thật trên trang, tránh chữ có dấu bị tách rời khi PDF dùng nhiều phông."""
    hang = {}
    for b in trang.get_text("rawdict")["blocks"]:
        for l in b.get("lines", []):
            for sp in l["spans"]:
                for c in sp["chars"]:
                    hang.setdefault(round(c["origin"][1] / 3), []).append((c["bbox"][0], c["bbox"][2], c["c"], sp["size"], c["origin"][1]))
    gop = []
    for k in sorted(hang):          # ký tự lệch vài phần điểm vẫn thuộc một dòng
        y = sum(c[4] for c in hang[k]) / len(hang[k])
        if gop and y - gop[-1][0] < 2.5:
            gop[-1][1].extend(hang[k])
        else:
            gop.append([y, hang[k]])
    kq = []
    for _, ds in gop:
        s, cuoi = "", None
        for x0, x1, c, co, _ in sorted(ds, key=lambda t: t[0]):
            if not c.strip():       # dấu cách có thể do thư viện tự thêm: chỉ tin khoảng hở thật
                continue
            if cuoi is not None and x0 - cuoi > co * 0.14:
                s += " | " if x0 - cuoi > co * 3 else " "
            s, cuoi = s + c, x1
        kq.append(s)
    return "\n".join(kq)


def _doc_pdf(data):
    import pymupdf
    dong, canh_bao, anh = [], [], []
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        if pdf.needs_pass:
            raise ValueError("PDF có mật khẩu, không đọc được. Hãy gỡ mật khẩu rồi tải lại.")
        n = pdf.page_count
        for i, trang in enumerate(pdf, 1):
            chu = _dong_pdf(trang)
            if len(chu.strip()) < 15:
                if trang.get_images():
                    anh.append(i)
                continue
            for l in chu.split("\n"):
                l = sach(l)
                if not l or re.fullmatch(r"(Trang\s*)?\d{1,3}(\s*/\s*\d{1,3})?", l) or "Tài liệu được in từ Hệ thống" in l:
                    continue
                truoc = dong[-1] if dong else None
                muc_luc = bool(re.search(r"\.{4,}\s*\d{1,3}$", l))
                noi = truoc and not muc_luc and not truoc[2] and not _DAU_DOAN.match(l) and not re.search(r"[.;:!?]$", truoc[0]) and not (l.isupper() or truoc[0].isupper()) and not re.match(r"^(Điều|Article)\s+\d+", truoc[0], re.I)
                if noi:
                    dong[-1] = (truoc[0] + " " + l, truoc[1], False)
                else:
                    dong.append((l, i, muc_luc))
    if anh and len(anh) == n:
        raise ValueError("PDF là ảnh quét, không có lớp chữ. Hãy dùng bản Word, hoặc nhận dạng chữ (OCR) trước.")
    if anh:
        canh_bao.append(f"{len(anh)} trang chỉ có ảnh quét, công cụ không đọc được: trang {', '.join(map(str, anh[:20]))}{'…' if len(anh) > 20 else ''}. Phải đọc tay các trang này.")
    return dong, [], canh_bao, n


# ------------------------------------------------------------------ vị trí
RX_DIEU = re.compile(r"^(?P<l>Điều|Article|Clause)\s+(?P<n>\d+)\s*[.:–\-)]?\s*(?P<t>.*)$", re.I)
RX_PL = re.compile(r"^(PHỤ\s*LỤC|APPENDIX|SCHEDULE|ANNEX)(?:\s+(?:SỐ\s*)?(?P<n>\d+|[IVX]+|[A-Z])\b)?(?P<t>.*)$", re.I)
RX_PHAN = re.compile(r"^(PHẦN|CHƯƠNG|PART|CHAPTER)\s+(THỨ\s+)?(\d+|[IVX]+|[A-Z])\b", re.I)
RX_KHOAN = re.compile(r"^(?P<k>\d{1,2}(?:\.\d{1,2}){1,3})[.)]?\s")
RX_SO = re.compile(r"^(?P<k>\d{1,2})[.)]\s")


def in_hoa(t):
    c = [x for x in t if x.isalpha()]
    return 6 <= len(t) <= 90 and len(c) >= 6 and not t.endswith((".", ";", ",")) and "|" not in t and sum(x.isupper() for x in c) / len(c) > 0.85


def doc(ten, data):
    duoi = ten.rsplit(".", 1)[-1].lower() if "." in ten else ""
    if duoi == "docx":
        try:
            dong, ghi_chu, canh_bao, trang = _doc_word(data)
        except (zipfile.BadZipFile, KeyError):
            raise ValueError("Tệp Word bị hỏng hoặc có mật khẩu. Mở bằng Word, lưu lại thành .docx rồi tải lên.")
    elif duoi == "pdf":
        dong, ghi_chu, canh_bao, trang = _doc_pdf(data)
    elif duoi == "doc":
        raise ValueError("Tệp Word cũ (.doc) chưa đọc được. Mở bằng Word, chọn Lưu thành .docx rồi tải lên.")
    else:
        raise ValueError(f"Chưa hỗ trợ định dạng .{duoi}. Chỉ nhận .docx và .pdf.")
    if not dong:
        raise ValueError("Tệp không có nội dung chữ. Nếu hợp đồng là ảnh quét thì cần bản Word hoặc nhận dạng chữ trước.")

    doan, tieu_de, muc, phan, khoan, truoc = [], [], "", "", "", None
    than = next((i for i, d in enumerate(dong) if re.match(r"(whereas|hôm nay|căn cứ|now,? therefore)", d[0], re.I)), 8)
    co_dieu = sum(1 for d in dong if not d[2] and RX_DIEU.match(d[0])) >= 3
    for i, (chu, tr, ml) in enumerate(dong):
        if ml or (chu == truoc and len(chu) > 20):
            continue
        truoc = chu
        d, pl, ph = RX_DIEU.match(chu), RX_PL.match(chu), RX_PHAN.match(chu)
        la_td = False
        # "Điều 5 của hợp đồng này…" giữa câu bị xuống dòng thì không phải tiêu đề
        if d and len(d["t"]) <= 130 and not re.match(r"^(của|và|hoặc|nêu|thì|,|;)", d["t"].strip(), re.I):
            muc, khoan, la_td = f"Điều {d['n']}", "", True
        elif pl and len(chu) <= 130 and (chu[:8].isupper() or pl["n"]) and not re.match(r"^\s*(này|kèm|của|là|đính|hợp đồng này)", pl["t"], re.I):
            muc, khoan, la_td = "Phụ lục" + (f" {pl['n']}" if pl["n"] else ""), "", True
        elif ph and len(chu) <= 130:
            phan, la_td = f"{ph[1].capitalize()} {ph[3]}", True
            muc, khoan = (phan, "") if not co_dieu else (muc, khoan)
        elif not co_dieu and in_hoa(chu) and i > than:
            muc, khoan, la_td = re.sub(r"^[\dIVX]+[.)]\s*", "", chu).capitalize()[:48], "", True
        else:
            k = RX_KHOAN.match(chu)
            if k:
                khoan = k["k"]
            elif RX_SO.match(chu) and muc.startswith("Điều"):
                khoan = muc[5:] + "." + RX_SO.match(chu)["k"]
        if la_td:
            tieu_de.append({"muc": muc, "text": chu[:130]})
        vt = muc or "Phần mở đầu"
        if khoan and not la_td:
            vt = f"Khoản {khoan}" if muc.startswith("Điều") and khoan.split(".")[0] == muc[5:] else f"{vt}, mục {khoan}"
        doan.append({"vt": vt + (f" (trang {tr})" if tr else ""), "muc": muc or "Phần mở đầu", "text": chu, "trang": tr, "tieu_de": la_td})
    return {"ten": ten, "doan": doan, "tieu_de": tieu_de, "ghi_chu": ghi_chu, "canh_bao": canh_bao, "trang": trang}


def toan_van(hd):
    """Toàn văn kèm mốc vị trí, dùng cho AI."""
    kq, cu = [], None
    for d in hd["doan"]:
        if d["vt"] != cu:
            cu = d["vt"]
            kq.append(f"[{cu}]")
        kq.append(d["text"])
    return "\n".join(kq)
