# -*- coding: utf-8 -*-
"""Kiểm thử bộ quy tắc, đọc tệp, lớp AI (giả lập) và báo cáo.  python tests/test_quy_tac.py
Thêm quy tắc mới thì thêm vào CO một câu phải bắt được và vào KHONG một câu dễ nhầm."""
import io
import os
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
from docx import Document

from core import bao_cao, doc_hop_dong, llm, ra_soat, trinh_ai
from core import kho_phap_ly as KHO

KH = KHO.tai(truc_tuyen=False)


def quet(*dong, vt=("TVGS",)):
    d = Document()
    for l in ("HỢP ĐỒNG TƯ VẤN GIÁM SÁT THI CÔNG",) + dong:
        d.add_paragraph(l)
    b = io.BytesIO(); d.save(b)
    return ra_soat.ra_soat(doc_hop_dong.doc("a.docx", b.getvalue()), KH, list(vt))


ma = lambda k: {p["ma"] for p in k["phat_hien"]}
CO = [
    ("phe_duyet", "Bên B kiểm tra và phê duyệt biện pháp thi công của nhà thầu."),
    ("tham_tra_tk", "Bên B thẩm tra thiết kế bản vẽ thi công."),
    ("to_chuc_nt", "Bên B tổ chức nghiệm thu công việc xây dựng và ký thay Chủ đầu tư."),
    ("viec_cdt", "Tư vấn thẩm định dự toán các gói thầu."),
    ("phat_tong_gt", "Mỗi lần vi phạm, Bên B bị phạt 8% giá trị hợp đồng."),
    ("bt_toan_bo", "Tư vấn phải bồi thường mọi thiệt hại phát sinh cho Bên A."),
    ("hoan_tra", "Bên B phải hoàn trả toàn bộ số tiền đã nhận."),
    ("cham_dut_tuy_y", "Chủ đầu tư được chấm dứt hợp đồng vào bất cứ lúc nào."),
    ("tt_phu_thuoc", "Thanh toán lần cuối sau khi dự án được quyết toán vốn và cơ quan nhà nước phê duyệt."),
    ("dao_chung_minh", "Bên B phải chịu trách nhiệm nếu không chứng minh được mình không có lỗi."),
    ("huy_bo", "Bên A có quyền hủy bỏ hợp đồng khi Bên B vi phạm."),
    ("tieng_nn", "Khi có khác biệt, bản tiếng Anh được ưu tiên áp dụng."),
    ("indemnify", "The Consultant shall indemnify and hold harmless the Employer."),
]
KHONG = [
    ("phe_duyet", "Bên B kiểm tra biện pháp thi công đã được Chủ đầu tư phê duyệt."),
    ("phe_duyet", "Bên B trình Bên A phê duyệt đề cương giám sát."),
    ("tham_tra_tk", "Bên B không thẩm tra thiết kế."),
    ("to_chuc_nt", "Bên B giúp Chủ đầu tư tổ chức nghiệm thu."),
    ("bt_toan_bo", "Bên A phải bồi thường toàn bộ thiệt hại cho Bên B."),
    ("lap_ho_so", "Bên B kiểm tra, đôn đốc nhà thầu lập hồ sơ hoàn công."),
    ("phat_tong_gt", "Tổng mức phạt không quá 8% giá trị phần hợp đồng bị vi phạm."),
    ("lien_doi", "Bên B không chịu trách nhiệm liên đới với nhà thầu."),
    ("bh_nghe_nghiep", "Bên B mua bảo hiểm trách nhiệm nghề nghiệp theo quy định pháp luật."),
]


def main():
    for m, c in CO:
        assert m in ma(quet(c)), f"Bỏ sót {m}: {c}"
    for m, c in KHONG:
        assert m not in ma(quet(c)), f"Báo nhầm {m}: {c}"
    # nghĩa vụ trong điều của Bên A không phải rủi ro của Bên B
    k = quet("Điều 1. Phạm vi", "Điều 2. Giá", "Điều 3. Nghĩa vụ của Bên A", "3.1. Phê duyệt biện pháp thi công.", "3.2. Bồi thường toàn bộ thiệt hại do chậm bàn giao.")
    assert not {"phe_duyet", "bt_toan_bo"} & ma(k)
    # cùng câu đó trong điều của Bên B thì phải bắt
    k = quet("Điều 1. Phạm vi", "Điều 2. Giá", "Điều 3. Nghĩa vụ của Bên B", "3.1. Phê duyệt biện pháp thi công.")
    assert "phe_duyet" in ma(k) and next(p for p in k["phat_hien"] if p["ma"] == "phe_duyet")["cho"][0]["vt"] == "Khoản 3.1"
    # có lãi chậm trả thì không báo thiếu; không có thì báo
    assert "thieu_lai_cham" in ma(quet("Bên A thanh toán trong vòng 14 ngày làm việc."))
    assert "thieu_lai_cham" not in ma(quet("Bên A chậm thanh toán thì phải trả lãi 0,03%/ngày."))
    # hợp đồng thẩm tra: thẩm tra thiết kế là đúng việc
    assert "tham_tra_tk" not in ma(quet("Bên B thẩm tra thiết kế bản vẽ thi công.", vt=("THAM_TRA_TK",)))

    mau = os.path.join(GOC, "tests", "samples")
    doc = lambda t: doc_hop_dong.doc(t, open(os.path.join(mau, t), "rb").read())
    xau, tot = doc("HD_mau_TVGS_bat_loi.docx"), doc("HD_mau_QLDA_TVGS_can_bang.docx")
    k1, k2 = ra_soat.ra_soat(xau, KH), ra_soat.ra_soat(tot, KH)
    assert xau["tieu_de"][0]["muc"] == "Điều 1", "không đọc được số điều đánh tự động của Word"
    assert ra_soat.dem(k1)["do"] >= 15 and ra_soat.dem(k2)["do"] == 0 and k2["bc"]["vai_tro"] == ["QLDA", "TVGS"]
    pdf = ra_soat.ra_soat(doc("HD_mau_TVGS_bat_loi.pdf"), KH)
    assert {p["ma"] for p in pdf["phat_hien"]} == ma(k1), "PDF và Word cho kết quả khác nhau"

    # AI giả lập: trích sai nguyên văn và viện dẫn văn bản hết hiệu lực phải bị đánh dấu; câu trả lời bị ngắt vẫn đọc được
    goc_goi = llm.call_llm
    llm.call_llm = lambda *a, **k: ('{"tom_tat":"Thử","thong_tin":{"thoi_han":"12 tháng"},"phat_hien":[{"cd":16,"muc":"DO","nhom":"PL","ten":"Phạt quá mức","vt":"Khoản 6.1","trich":"bị phạt 12% giá trị hợp đồng","van_de":"x","can_cu":"Điều 19 Nghị định 06/2021/NĐ-CP","de_xuat":"y"},'
                                    '{"cd":3,"muc":"CAM","nhom":"PL","ten":"Bịa","vt":"Khoản 9.9","trich":"câu này không có trong hợp đồng","van_de":"x","can_cu":"","de_xuat":"y"}],"chu_de":[{"so":1,"vt":"","nhan_xet":"chưa')
    try:
        k3 = trinh_ai.chay(dict(provider="openai", model="thu", key="x"), xau, k1, KH)
    finally:
        llm.call_llm = goc_goi
    p = {x["ten"]: x for x in k3["phat_hien"]}
    assert p["Phạt quá mức"]["kiem"] and not p["Bịa"]["kiem"] and k3["tt"]["thoi_han"] == "12 tháng"
    assert any("hết hiệu lực" in g for g in k3["ghi_chu"]) and any("ngắt giữa chừng" in g for g in k3["ghi_chu"])
    he, _, cat = trinh_ai.loi_nhac(xau, k1)
    assert "mau_QD1040_2026" in he and not cat

    # căn cứ của bộ quy tắc phải còn hiệu lực theo kho; kho đổi thì kết quả tự đổi theo, không cần sửa mã nguồn
    het, thieu = ra_soat.kiem_tra_can_cu(KH)
    assert not het and not thieu, f"Bộ quy tắc dẫn văn bản hết hiệu lực {het}, kho chưa có {thieu}"
    import copy
    gia = copy.deepcopy(KH)
    gia["vb"][KHO.khoa("210/2026/NĐ-CP")].update({"Tình trạng": KHO.HET, "Ký hiệu thay thế": "999/2030/NĐ-CP"})
    x = ra_soat.ra_soat(xau, gia)
    assert any("nay là 999/2030/NĐ-CP" in p["can_cu"] for p in x["phat_hien"]) and ra_soat.kiem_tra_can_cu(gia)[0]

    for k in (k1, k2, k3):
        d = Document(io.BytesIO(bao_cao.lap(k)))
        assert d.sections[0].page_width.mm > 209 and d.sections[1].page_width > d.sections[1].page_height and len(d.sections) == 3
    print(f"Đạt: {len(CO)} câu phải bắt, {len(KHONG)} câu dễ nhầm, 4 hợp đồng mẫu, lớp AI giả lập, báo cáo Word.")


if __name__ == "__main__":
    main()
