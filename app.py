# -*- coding: utf-8 -*-
"""RÀ SOÁT HỢP ĐỒNG TƯ VẤN – tìm điểm bất lợi cho đơn vị tư vấn (Bên B), xuất báo cáo Word.
Người xây dựng: Hoàng Đức Vũ – Phòng Kỹ thuật, Công ty CP TEXO Tư vấn và Đầu tư

Trên máy: bấm 2_MO_CONG_CU.bat.  Streamlit Cloud: tệp chính là app.py.
"""
import html
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import streamlit as st

from core import bao_cao, doc_hop_dong, llm, trinh_ai, ui
from core import kho_phap_ly as KHO
from core import ra_soat as RS
from core import vai_tro as VT
from core.phien_ban import NGAY_QUY_TAC, NGUOI_XAY_DUNG, PHIEN_BAN
from core.quy_tac import CAM, DO, DOC_LAI, NHAN, XANH

TEP_KHOA = Path(__file__).parent / ".secrets_local.json"
# Chỉ bộ mở nhanh trên máy cá nhân mới đặt biến này. Trên Streamlit Cloud mọi người dùng chung một máy chủ,
# nên không đọc và không lưu khóa AI ra tệp.
TAI_MAY = os.environ.get("TEXO_CHAY_TAI_MAY") == "1"
KHONG_AI, TU_DO = "Không dùng AI", "Tự nhận diện"
GIO_VN = timezone(timedelta(hours=7))

ui.mo_app()
ss = st.session_state
ss.setdefault("mo_hinh", {})


def khoa_da_luu():
    try:
        return json.loads(TEP_KHOA.read_text(encoding="utf-8")) if TAI_MAY else {}
    except (OSError, ValueError):
        return {}


def ghi_khoa(d):
    TEP_KHOA.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


@st.cache_data(ttl=300, show_spinner=False)
def doc_kho():
    """Tự lấy kho mới khi mở app; người dùng không phải bấm gì."""
    try:
        if st.secrets.get("KHO_PHAP_LY_ID"):
            os.environ["KHO_PHAP_LY_ID"] = st.secrets["KHO_PHAP_LY_ID"]
    except Exception:       # không có tệp secrets
        pass
    return KHO.tai(luu_lai=TAI_MAY)


kho = doc_kho()

# =============================================================================== THANH BÊN
cfg = None
with st.sidebar:
    st.markdown("#### Trợ lý AI (tùy chọn)")
    ncc = st.selectbox("Nhà cung cấp", [KHONG_AI] + list(llm.PROVIDERS), format_func=lambda k: llm.PROVIDERS[k]["label"] if k in llm.PROVIDERS else k)
    if ncc == KHONG_AI:
        st.caption("Đang rà soát bằng bộ quy tắc: miễn phí, không gửi hợp đồng cho nhà cung cấp AI.")
    else:
        P, cu = llm.PROVIDERS[ncc], khoa_da_luu().get(ncc, {})
        khoa = st.text_input("Khóa truy cập AI (API key)", value=cu.get("key", ""), type="password", help=P["note"], key="khoa_" + ncc).strip()
        may_chu = st.text_input("Địa chỉ máy chủ AI", value=cu.get("base_url", ""), placeholder="https://openrouter.ai/api/v1").strip() if P["needs_base_url"] else ""
        if ui.rong(st.button, "Lấy danh sách mô hình", disabled=not khoa):
            with st.spinner("Đang lấy danh sách mô hình…"):
                ok, res = llm.list_models(ncc, khoa, may_chu or None)
            if ok and res:
                ss.mo_hinh[ncc] = res
            else:
                st.error(res if not ok else "Khóa hợp lệ nhưng chưa có mô hình nào dùng được.")
        ds, mo_hinh = ss.mo_hinh.get(ncc, []), None
        if ds:
            md = llm.pick_default(ds)
            mo_hinh = st.selectbox("Mô hình AI", ds, index=ds.index(md) if md in ds else 0)
            if ui.rong(st.button, "Kiểm tra kết nối"):
                with st.spinner("Đang gọi thử…"):
                    ok, tb = llm.test_connection(ncc, mo_hinh, khoa, may_chu or None)
                (st.success if ok else st.error)("Kết nối tốt." if ok else tb)
        if TAI_MAY:
            d = khoa_da_luu()
            if st.checkbox("Lưu khóa trên máy này", value=bool(cu.get("key")), key="luu_" + ncc):
                moi = {"key": khoa, "base_url": may_chu}
                if khoa and d.get(ncc) != moi:
                    ghi_khoa({**d, ncc: moi})
            elif ncc in d:
                ghi_khoa({k: v for k, v in d.items() if k != ncc})
        st.caption("Khi chạy AI, toàn văn hợp đồng và mức đàm phán của TEXO được gửi tới nhà cung cấp đã chọn. Không dùng với hợp đồng có cam kết bảo mật chặt."
                   + (" Chỉ lưu khóa trên máy cá nhân." if TAI_MAY else " Khóa chỉ giữ trong phiên làm việc này."))
        if khoa and mo_hinh and (may_chu or not P["needs_base_url"]):
            cfg = {"provider": ncc, "model": mo_hinh, "key": khoa, "base_url": may_chu or None}
    st.divider()
    st.markdown("#### Dữ liệu đối chiếu")
    st.caption(f"Bộ quy tắc cập nhật ngày {NGAY_QUY_TAC}. Kho pháp lý có {kho['so_co']} văn bản, cập nhật ngày {kho['ngay']}."
               + ("" if kho["moi"] else " Chưa kết nối được mạng, đang dùng dữ liệu đã lưu."))
    cu_het, _ = RS.kiem_tra_can_cu(kho)
    if cu_het:
        st.warning("Kho pháp lý báo căn cứ của bộ quy tắc đã hết hiệu lực: " + ", ".join(cu_het) + ". Kết quả đã tự ghi văn bản thay thế; báo người phụ trách cập nhật bộ quy tắc.")
    st.divider()
    ui.nut_dang_xuat()
    st.markdown(f'<div class="chan">Bản {PHIEN_BAN}<br>Người xây dựng: {NGUOI_XAY_DUNG}</div>', unsafe_allow_html=True)

ui.dau_trang(ui.nhan("Quy tắc + AI", "la") if cfg else ui.nhan("AI chưa đủ cấu hình", "cam") if ncc != KHONG_AI else ui.nhan("Chế độ quy tắc", "xanh"))

# =============================================================================== 1. CHỌN HỢP ĐỒNG
with ui.the("tai"):
    ui.muc(1, "Chọn hợp đồng cần rà soát")
    tai = st.file_uploader("Hợp đồng", type=["docx", "pdf"], label_visibility="collapsed")
    with st.expander("Hướng dẫn sử dụng"):
        st.markdown("""
1. Kéo thả hợp đồng vào ô trên. Nên dùng tệp Word: công cụ đọc được số điều, ghi chú (comment), bản còn đánh dấu chỉnh sửa. PDF phải có lớp chữ.
2. Kiểm tra **bối cảnh** ở bước 2 (vai trò, nguồn vốn, thời điểm ký). Nhận diện chưa đúng thì chọn lại, kết quả tự cập nhật.
3. Đọc các điểm 🔴 trước. **Pháp lý** là điểm phải sửa dù Lãnh đạo đã chấp nhận điều kiện thương mại; **Thương mại** là điểm Lãnh đạo quyết định.
4. Bổ sung thông tin hợp đồng còn trống rồi tải báo cáo Word.
5. Có khóa AI thì bấm **Phân tích sâu bằng AI**: AI đọc toàn văn trên nền bộ quy tắc, mất khoảng 1–5 phút.

**Lưu ý**
- Bộ quy tắc nhận theo mẫu câu, có thể bỏ sót cách diễn đạt lạ hoặc báo nhầm. ⚪ nghĩa là có điều khoản nhưng không thấy mẫu câu bất lợi, cần người đọc lại.
- Phạm vi, giá, thanh toán thường nằm ở phụ lục: ghép phụ lục vào cùng tệp trước khi rà soát.
- Bảng giá không được cộng lại; người rà soát tự kiểm tra số học.
""")
if not tai:
    st.stop()

du_lieu = tai.getvalue()
ma = f"{tai.name}|{len(du_lieu)}|{hash(du_lieu)}"
if ss.get("ma") != ma:          # tệp mới: xóa kết quả của tệp cũ
    for k in [k for k in ss if k.startswith(("tt_", "chon_"))] + ["kq_ai", "hd"]:
        ss.pop(k, None)
    ss.ma, ss.bat_dau = ma, datetime.now(GIO_VN)
    try:
        with st.spinner("Đang đọc hợp đồng…"):
            ss.hd = doc_hop_dong.doc(tai.name, du_lieu)
    except ValueError as e:
        ss.loi = str(e)
    except Exception as e:      # tệp lạ: báo rõ thay vì hiện màn hình lỗi
        ss.loi = f"Không đọc được tệp ({type(e).__name__}). Mở bằng Word, lưu lại thành .docx rồi tải lên."
if "hd" not in ss:
    st.error(ss.get("loi", "Không đọc được tệp."))
    st.stop()
hd = ss.hd

# =============================================================================== 2. BỐI CẢNH
goc = RS.boi_canh(hd)
LC_VT = {TU_DO: None, VT.TEN_KET_HOP: ["QLDA", "TVGS"], **{v["ten"]: [k] for k, v in VT.VAI_TRO.items()}}
with ui.the("boi_canh"):
    ui.muc(2, "Kiểm tra bối cảnh")
    a, b, c = st.columns(3)
    c_vt = a.selectbox("Vai trò tư vấn", list(LC_VT), key="chon_vt", format_func=lambda k: f"Tự nhận diện: {VT.thong_tin(goc['vai_tro'])['ten']}" if k == TU_DO else k)
    c_von = b.selectbox("Nguồn vốn", [TU_DO, RS.TU, RS.CONG], key="chon_von", format_func=lambda k: f"Tự nhận diện: {goc['von']}" if k == TU_DO else k)
    c_ky = c.selectbox("Thời điểm ký", ["Từ 01/7/2026", "Trước 01/7/2026"], index=int(goc["truoc_7_2026"]), key="chon_ky")
    kq = RS.ra_soat(hd, kho, LC_VT[c_vt], None if c_von == TU_DO else c_von, c_ky.startswith("Trước"))
    khoa_bc = (c_vt, c_von, c_ky)
    if kq["bc"]["von"] == RS.CHUA_RO:
        st.warning("Hợp đồng không ghi rõ nguồn vốn. Hãy chọn nguồn vốn để áp dụng đúng trần phạt (12% vốn công, 8% vốn tư nhân). Đang tạm tính theo vốn tư nhân.")
    for v in kq["vt"]["chi_tiet"]:
        with st.expander(f"Phạm vi chuẩn, căn cứ: {v['ten']}"):
            st.markdown(f"**Phạm vi chuẩn:** {v['pham_vi']}\n\n**Căn cứ:** {v['can_cu']}" + (f"\n\n**Yêu cầu độc lập:** {v['doc_lap']}" if v["doc_lap"] else "") + f"\n\n**Lưu ý:** {v['luu_y']}")
    if cfg:
        if ui.rong(st.button, "Phân tích sâu bằng AI", type="primary"):
            with st.spinner("AI đang đọc toàn văn hợp đồng, thường mất 1–5 phút. Giữ nguyên trang này…"):
                try:
                    ss.kq_ai = (khoa_bc, trinh_ai.chay(cfg, hd, kq, kho))
                except Exception as e:
                    st.error(f"AI chưa trả được kết quả: {e} Kết quả của bộ quy tắc bên dưới vẫn dùng được.")

ai = ss.get("kq_ai")
if ai and ai[0] != khoa_bc:
    st.info("Bối cảnh đã thay đổi sau khi chạy AI, đang hiện kết quả của bộ quy tắc. Chạy lại AI nếu cần.")
elif ai:
    if st.radio("Kết quả đang xem", ["Có AI", "Chỉ bộ quy tắc"], horizontal=True) == "Có AI":
        kq = ai[1]

# =============================================================================== 3. KẾT QUẢ
n = RS.dem(kq)
e = html.escape
LOAI = {"PL": "Pháp lý", "TM": "Thương mại"}


def hien(p):
    with st.expander(f"{p['muc']} **{p['ten']}** · {LOAI[p['nhom']]} · " + (", ".join(dict.fromkeys(c["vt"] for c in p["cho"][:4])) + ("…" if len(p["cho"]) > 4 else "") or "không có trong hợp đồng")):
        for c in p["cho"][:8]:
            st.markdown(f'<div class="trich"><b>{e(c["vt"])}</b>: {e(c["trich"])}</div>', unsafe_allow_html=True)
        if len(p["cho"]) > 8:
            st.caption(f"Còn {len(p['cho']) - 8} chỗ khác: " + ", ".join(dict.fromkeys(c["vt"] for c in p["cho"][8:])))
        if not p.get("kiem", True):
            st.warning("Trích dẫn này không khớp nguyên văn hợp đồng, cần đối chiếu lại.")
        st.markdown(f"**Hậu quả:** {p['van_de']}" + (f"\n\n**Căn cứ:** {p['can_cu']}" if p["can_cu"] else "") + f"\n\n**Đề xuất:** {p['de_xuat']}")


with ui.the("ket_qua"):
    ui.muc(3, "Kết quả rà soát")
    ui.o_so_lieu([(n["do"], "Phải sửa", f"{n['do_pl']} pháp lý, {n['do_tm']} thương mại", "do" if n["do"] else "la"), (n["cam"], "Nên sửa", "điểm cần cải thiện", "cam" if n["cam"] else "la"),
                  (n["xanh"], "Có lợi cần giữ", "điều khoản bảo vệ TEXO", "la"), (f"{n['phu']}/21", "Chủ đề có trong hợp đồng", "theo khung 21 chủ đề", "xanh")])
    ui.ket_luan(e(kq["tom_tat"]), "do" if n["do"] else "cam" if n["cam"] else "la")
    ten_tab = [f"Phải sửa ({n['do']})", f"Nên sửa ({n['cam']})", "Số liệu", f"Cần giữ ({n['xanh']})", "21 chủ đề", f"Văn bản viện dẫn ({len(kq['van_ban'])})", f"Ghi chú ({len(kq['ghi_chu']) + len(kq['comment'])})"]
    t = st.tabs(ten_tab)
    for tab, muc in ((t[0], DO), (t[1], CAM)):
        with tab:
            ds = [p for p in kq["phat_hien"] if p["muc"] == muc]
            for nh, chu in (("PL", "Pháp lý, vai trò, hậu kiểm: phải sửa dù đã chấp nhận điều kiện thương mại"), ("TM", "Thương mại: Lãnh đạo quyết định")):
                cua = [p for p in ds if p["nhom"] == nh]
                if cua:
                    st.markdown(f"**{chu}**")
                    for p in cua:
                        hien(p)
            if not ds:
                st.success("Không có điểm nào ở mức này.")
    with t[2]:
        if kq["so_lieu"]:
            ui.rong(st.dataframe, [{"Mức độ": f"{x['muc']} {'Đạt' if x['muc'] == XANH else NHAN[x['muc']]}", "Nội dung": x["nd"], "Trong hợp đồng": x["hd"], "Vị trí": x["vt"], "TEXO đề nghị": x["de_nghi"], "Mức nhượng tối đa": x["toi_thieu"], "Pháp luật": x["luat"]} for x in kq["so_lieu"]], hide_index=True)
        else:
            st.info("Không đọc được số liệu tạm ứng, bảo đảm, thanh toán, phạt. Kiểm tra trong phụ lục.")
    with t[3]:
        for x in kq["co_loi"]:
            st.markdown(f'**{XANH} {e(x["ten"])}** ({e(x["vt"])}): {e(x["nd"])}<div class="trich">{e(x["trich"])}</div>', unsafe_allow_html=True)
        if not kq["co_loi"]:
            st.info("Không thấy điều khoản bảo vệ đơn vị tư vấn.")
    with t[4]:
        ui.rong(st.dataframe, [{"Chủ đề": (f"{x['so']}. " if x["so"] <= 21 else "") + x["ten"], "Mức độ": f"{x['muc']} {'Đạt' if x['muc'] == XANH else NHAN[x['muc']]}", "Vị trí": x["vt"], "Vấn đề": x["van_de"].replace("\n", " "), "Đề xuất": x["de_xuat"].replace("\n", " ")} for x in kq["chu_de"]],
                hide_index=True, height=520)
    with t[5]:
        if kq["van_ban"]:
            ui.rong(st.dataframe, [{"Văn bản": x["ten"], "Tình trạng": x["nhan"], "Thay thế, ghi chú": x["ghi"], "Vị trí": x["vt"], "Cách ghi cần sửa": x["sua"], "Dữ liệu": x["nguon"]} for x in kq["van_ban"]], hide_index=True)
            st.caption(f"Theo kho pháp lý cập nhật ngày {kho['ngay']}. Mục ghi Đề nghị kiểm tra thêm là kho chưa có dữ liệu.")
        else:
            st.info("Hợp đồng không viện dẫn văn bản có số hiệu.")
    with t[6]:
        for g in kq["ghi_chu"]:
            st.markdown("- " + g)
        for c in kq["comment"]:
            st.markdown(f'<div class="trich"><b>{e(c["nguoi"])} {e(c["ngay"])}</b>: {e(c["text"])}</div>', unsafe_allow_html=True)
        if not kq["ghi_chu"] and not kq["comment"]:
            st.info("Không có ghi chú.")

# =============================================================================== 4. BÁO CÁO
with ui.the("bao_cao"):
    ui.muc(4, "Bổ sung thông tin và tải báo cáo")
    cot, tt = st.columns(2), {}
    for i, (k, ten) in enumerate(RS.TEN_TRUONG.items()):
        o = "tt_" + k + ("_ai" if kq["che_do"] != "Bộ quy tắc" else "")
        ss.setdefault(o, kq["tt"].get(k, ""))
        tt[k] = cot[i % 2].text_input(ten, key=o, placeholder="Chưa đọc được, nhập tay nếu cần").strip()
    nguoi = cot[0].text_input("Người rà soát", key="tt_nguoi", placeholder="Họ tên người dùng công cụ")
    ten_tep = re.sub(r"[^\w .-]+", " ", Path(tai.name).stem).strip()[:70]
    try:
        ui.rong(st.download_button, "Tải báo cáo Word", type="primary", data=bao_cao.lap(kq, tt, nguoi.strip(), ss.bat_dau),
                file_name=f"Bao cao ra soat HD - {ten_tep} - {datetime.now(GIO_VN):%Y%m%d_%H%M}.docx", mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    except Exception as err:
        st.error(f"Chưa lập được báo cáo: {err}")
    st.caption("Báo cáo chừa chỗ ký tay. Người rà soát đọc lại trên hợp đồng gốc trước khi trình.")
