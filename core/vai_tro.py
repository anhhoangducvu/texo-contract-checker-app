# -*- coding: utf-8 -*-
"""Vai trò tư vấn: phạm vi chuẩn, căn cứ, yêu cầu độc lập, cách nhận diện. Nguồn: du_lieu/tri_thuc/cac_vai_tro_tu_van.md"""
import re

VAI_TRO = {
    "TVGS": dict(
        ten="Tư vấn giám sát thi công (TVGS)", nhan="TVGS",
        rx=r"giám sát (thi công|xây dựng|xây lắp|lắp đặt)|tư vấn giám sát|\btvgs\b|construction supervision|supervision (service|consult)",
        pham_vi="Kiểm tra năng lực nhà thầu, biện pháp thi công so với hồ sơ đã được chấp thuận; xem xét và chấp thuận nội dung nhà thầu trình; kiểm tra vật liệu, thiết bị; đôn đốc tiến độ; giám sát an toàn; đề nghị điều chỉnh thiết kế khi phát hiện sai sót; yêu cầu tạm dừng khi không bảo đảm chất lượng, an toàn; nghiệm thu, xác nhận khối lượng và bản vẽ hoàn công.",
        can_cu="Điều 20 NĐ 207/2026/NĐ-CP. Năng lực cá nhân: Điều 37 NĐ 212/2026/NĐ-CP. Năng lực tổ chức: tự công khai theo Điều 41 NĐ 212/2026/NĐ-CP, không bắt buộc chứng chỉ tổ chức.",
        doc_lap="Công trình vốn nhà nước, PPP: tổ chức giám sát không được kiểm định công trình do mình giám sát (điểm b khoản 5 Điều 20 NĐ 207/2026/NĐ-CP). Vốn tư nhân vẫn nên tách để tránh xung đột lợi ích.",
        luu_y="Không nhận thẩm tra thiết kế, phê duyệt biện pháp thi công, lập hồ sơ nghiệm thu thay nhà thầu."),
    "QLDA": dict(
        ten="Tư vấn quản lý dự án (QLDA)", nhan="đơn vị QLDA",
        rx=r"quản lý dự án|\b(tv)?qlda\b|project management",
        pham_vi="Lập kế hoạch; quản lý tiến độ, chi phí, khối lượng, đấu thầu, hợp đồng, thiết kế, chất lượng, an toàn, môi trường; tổ chức công trường; chạy thử, bàn giao.",
        can_cu="Điều 44, Điều 46 NĐ 217/2026/NĐ-CP (hình thức thuê tư vấn QLDA); NĐ 212/2026/NĐ-CP (năng lực); mẫu Phụ lục III QĐ 1040/QĐ-BXD.",
        doc_lap="",
        luu_y="Tư vấn tham mưu, Chủ đầu tư quyết định và chịu trách nhiệm. Ủy quyền phải theo danh mục có giới hạn, kèm danh mục việc không ủy quyền."),
    "THAM_TRA_TK": dict(
        ten="Tư vấn thẩm tra thiết kế", nhan="đơn vị thẩm tra thiết kế",
        rx=r"thẩm tra (hồ sơ |bản vẽ )?(thiết kế|tkkt|tkbvtc|bản vẽ)|design (appraisal|verification)",
        pham_vi="Sự phù hợp của thiết kế bước sau so với bước trước; tuân thủ quy chuẩn, tiêu chuẩn; an toàn công trình (kiểm tính độc lập kết cấu); công nghệ, phòng cháy, môi trường.",
        can_cu="Luật Xây dựng 135/2025/QH15; NĐ 217/2026/NĐ-CP; NĐ 212/2026/NĐ-CP (năng lực). Tra điều khoản cụ thể theo bước thiết kế trước khi viện dẫn.",
        doc_lap="Độc lập về pháp lý, tài chính với nhà thầu thiết kế; có quyền bảo lưu kết quả, từ chối yêu cầu làm sai lệch.",
        luu_y="Ghi rõ thẩm tra bước nào (cơ sở, kỹ thuật, bản vẽ thi công). Không gánh trách nhiệm của người thiết kế, người thẩm định, phê duyệt."),
    "THAM_TRA_DT": dict(
        ten="Tư vấn thẩm tra dự toán, tổng mức đầu tư", nhan="đơn vị thẩm tra dự toán",
        rx=r"thẩm tra.{0,25}(dự toán|tổng mức)",
        pham_vi="Khối lượng dự toán so với thiết kế; định mức, đơn giá; giá trị sau thẩm tra; phân tích tăng, giảm.",
        can_cu="Luật Xây dựng 135/2025/QH15; NĐ 206/2026/NĐ-CP (quản lý chi phí); năng lực định giá xây dựng theo NĐ 212/2026/NĐ-CP.",
        doc_lap="Độc lập với nhà thầu lập thiết kế, dự toán.",
        luu_y="Trách nhiệm theo kết quả thẩm tra, không bao trùm trách nhiệm của người lập dự toán."),
    "KIEM_DINH": dict(
        ten="Tư vấn kiểm định chất lượng công trình", nhan="đơn vị kiểm định",
        rx=r"kiểm định (chất lượng|công trình|kết cấu|xây dựng)",
        pham_vi="Khảo sát hiện trạng; thí nghiệm, kiểm tra cường độ, cốt thép; đánh giá an toàn chịu lực; lập báo cáo kiểm định.",
        can_cu="Điều 8 NĐ 207/2026/NĐ-CP; NĐ 212/2026/NĐ-CP (năng lực).",
        doc_lap="Công trình vốn nhà nước, PPP: đơn vị đang giám sát công trình không được kiểm định công trình đó.",
        luu_y="Ghi rõ phương pháp, khối lượng thí nghiệm, đơn giá. Không bao trùm chất lượng thi công của nhà thầu."),
    "KHAO_SAT": dict(
        ten="Tư vấn khảo sát xây dựng", nhan="đơn vị khảo sát", rx=r"khảo sát (xây dựng|địa chất|địa hình)",
        pham_vi="Lập phương án, thực hiện khảo sát, lập báo cáo kết quả theo nhiệm vụ được duyệt.",
        can_cu="Luật Xây dựng 135/2025/QH15; NĐ 207/2026/NĐ-CP; NĐ 212/2026/NĐ-CP.", doc_lap="",
        luu_y="Khảo sát công trình từ cấp II thuộc diện bắt buộc mua bảo hiểm trách nhiệm nghề nghiệp (Điều 10 Luật Xây dựng 135/2025/QH15)."),
    "THIET_KE": dict(
        ten="Tư vấn thiết kế xây dựng", nhan="đơn vị thiết kế", rx=r"tư vấn thiết kế|thiết kế (xây dựng|bản vẽ thi công|kỹ thuật|cơ sở)|design consult",
        pham_vi="Lập hồ sơ thiết kế theo bước; giám sát tác giả.",
        can_cu="Luật Xây dựng 135/2025/QH15; NĐ 207/2026/NĐ-CP; NĐ 212/2026/NĐ-CP.", doc_lap="",
        luu_y="Thiết kế công trình từ cấp II thuộc diện bắt buộc mua bảo hiểm trách nhiệm nghề nghiệp. Giám sát tác giả khác với giám sát thi công."),
    "LAP_DA": dict(
        ten="Tư vấn lập dự án, báo cáo nghiên cứu khả thi", nhan="đơn vị lập dự án", rx=r"lập (báo cáo nghiên cứu|dự án đầu tư|báo cáo kinh tế)",
        pham_vi="Lập báo cáo nghiên cứu khả thi hoặc báo cáo kinh tế – kỹ thuật.",
        can_cu="Luật Xây dựng 135/2025/QH15; NĐ 217/2026/NĐ-CP.", doc_lap="", luu_y="Ghi rõ sản phẩm và trách nhiệm theo giai đoạn."),
}
KET_HOP = "QLDA_TVGS"
TEN_KET_HOP = "QLDA kết hợp TVGS"


def nhan_dien(doan):
    """Ưu tiên tên hợp đồng, tên gói thầu ở phần đầu; sau đó mới tới số lần nhắc. Trả danh sách mã vai trò, vai trò chính đứng đầu."""
    dau = [d["text"] for d in doan[:45]]
    ten = [t for t in dau if re.search(r"^(hợp đồng|gói thầu|v/v|về việc|\(?tư vấn|tên (gói thầu|công việc))|hợp đồng (dịch vụ )?tư vấn|consultan\w+ (agreement|contract|service)|agreement for", t, re.I) and len(t) < 260]
    toan = "\n".join(d["text"] for d in doan)
    diem = {}
    for k, v in VAI_TRO.items():
        a = sum(1 for t in ten if re.search(v["rx"], t, re.I))
        diem[k] = (a, len(re.findall(v["rx"], toan, re.I)))
    o_ten = [k for k in diem if diem[k][0]]
    # "Ban quản lý dự án …" trong tên Chủ đầu tư không phải vai trò QLDA
    if "QLDA" in o_ten and not any(re.search(r"tư vấn[^.\n]{0,60}(quản lý dự án|qlda)|project management", t, re.I) for t in ten):
        o_ten.remove("QLDA")
    if o_ten:
        return sorted(o_ten, key=lambda k: diem[k], reverse=True)
    con = sorted((k for k in diem if diem[k][1] >= 2), key=lambda k: diem[k][1], reverse=True)
    return con[:1]


def thong_tin(ds):
    """Gộp thông tin của một hoặc nhiều vai trò để hiển thị và đưa vào báo cáo."""
    if not ds:
        return dict(ten="Chưa nhận diện được", nhan="đơn vị tư vấn", ds=[], chi_tiet=[])
    v = [VAI_TRO[k] for k in ds]
    ten = TEN_KET_HOP if set(ds) == {"QLDA", "TVGS"} else " + ".join(x["ten"] for x in v)
    return dict(ten=ten, nhan=v[0]["nhan"] if len(ds) == 1 else "đơn vị tư vấn", ds=ds, chi_tiet=v)
