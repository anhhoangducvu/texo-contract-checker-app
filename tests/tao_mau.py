# -*- coding: utf-8 -*-
"""Tạo hợp đồng mẫu để kiểm thử. Tên dự án, công ty trong mẫu đều là tưởng tượng.  python tests/tao_mau.py"""
import os

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

RA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples")


def danh_so(doc):
    """Danh sách tự động kiểu Điều 1. / 1.1. như hợp đồng thực tế; số không nằm trong chữ của đoạn."""
    goc = doc.part.numbering_part.element
    a = OxmlElement("w:abstractNum"); a.set(qn("w:abstractNumId"), "90")
    for i, mau in enumerate(("Điều %1.", "%1.%2.", "%3)")):
        l = OxmlElement("w:lvl"); l.set(qn("w:ilvl"), str(i))
        for t, v in (("start", "1"), ("numFmt", "lowerLetter" if i == 2 else "decimal"), ("lvlText", mau)):
            e = OxmlElement("w:" + t); e.set(qn("w:val"), v); l.append(e)
        a.append(l)
    goc.insert(0, a)
    n = OxmlElement("w:num"); n.set(qn("w:numId"), "90")
    e = OxmlElement("w:abstractNumId"); e.set(qn("w:val"), "90"); n.append(e); goc.append(n)


def doan(doc, chu, cap=None):
    p = doc.add_paragraph(chu)
    if cap is not None:
        np = OxmlElement("w:numPr")
        for t, v in (("ilvl", str(cap)), ("numId", "90")):
            e = OxmlElement("w:" + t); e.set(qn("w:val"), v); np.append(e)
        p._p.get_or_add_pPr().append(np)


TVGS = """CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM
HỢP ĐỒNG TƯ VẤN GIÁM SÁT THI CÔNG XÂY DỰNG
Số: 01/2026/HĐTV/MINHHOA-TEXO
Dự án: Nhà máy linh kiện Minh Họa
Gói thầu: Tư vấn giám sát thi công xây dựng và lắp đặt thiết bị
Căn cứ Luật Xây dựng số 50/2014/QH13;
Căn cứ Nghị định số 06/2021/NĐ-CP ngày 26/01/2021 của Chính phủ;
Căn cứ Nghị định số 210/2026/NĐ-CP về hợp đồng xây dựng;
Hôm nay, ngày 10 tháng 12 năm 2026, chúng tôi gồm:
Bên A (Chủ đầu tư): Công ty TNHH Minh Họa Việt Nam
Bên B (Tư vấn): Công ty Cổ phần TEXO Tư vấn và Đầu tư
#Phạm vi công việc
##Nội dung công việc bao gồm nhưng không giới hạn các công việc sau:
###Thẩm tra thiết kế bản vẽ thi công trước khi phát hành;
###Kiểm tra và phê duyệt biện pháp thi công của nhà thầu;
###Lập hồ sơ hoàn công, hồ sơ nghiệm thu theo quy định;
###Kiểm tra vật liệu, thiết bị trước khi đưa vào công trình.
#Giá hợp đồng và thanh toán
##Giá hợp đồng trọn gói là 4.850.000.000 đồng, không được điều chỉnh trong suốt thời gian thực hiện.
##Bên A tạm ứng cho Bên B 10% giá hợp đồng.
##Bên A thanh toán hằng tháng trong vòng 45 ngày kể từ ngày nhận đủ hồ sơ. Bên A có quyền từ chối thanh toán nếu hồ sơ chưa đầy đủ.
##Đợt cuối được thanh toán sau khi Chủ đầu tư quyết toán dự án hoàn thành.
#Bảo đảm thực hiện hợp đồng
##Bên B nộp bảo đảm thực hiện hợp đồng bằng 5% giá hợp đồng, vô điều kiện, không hủy ngang.
#Quyền và nghĩa vụ của Bên A
##Cung cấp hồ sơ thiết kế, giấy phép xây dựng.
##Phê duyệt biện pháp thi công, bản vẽ thi công.
##Bồi thường toàn bộ thiệt hại do cung cấp sai tài liệu.
#Quyền và nghĩa vụ của Bên B
##Bố trí nhân sự theo Phụ lục 2. Việc thay đổi nhân sự phải báo trước 30 ngày và được Bên A chấp thuận trước bằng văn bản.
##Làm việc kể cả ngày nghỉ, lễ, tết khi Bên A yêu cầu.
##Mua bảo hiểm trách nhiệm nghề nghiệp với mức tối thiểu bằng giá hợp đồng.
#Phạt vi phạm và bồi thường
##Bên B vi phạm bất kỳ nghĩa vụ nào thì bị phạt 12% giá trị hợp đồng.
##Bên B chậm nộp báo cáo bị phạt 0.1%/ngày.
##Bên B bồi thường toàn bộ thiệt hại trực tiếp và gián tiếp, chịu trách nhiệm liên đới với nhà thầu thi công.
#Chấm dứt hợp đồng
##Bên A có quyền chấm dứt hợp đồng bất kỳ lúc nào bằng thông báo trước 07 ngày.
##Khi chấm dứt do lỗi của Bên B, Bên B hoàn trả toàn bộ số tiền đã nhận.
#Điều khoản chung
##Tranh chấp được giải quyết tại Tòa án nhân dân có thẩm quyền. Quyết định của Bên A là quyết định cuối cùng.
##Bên B bảo mật thông tin của dự án vô thời hạn."""

CAN_BANG = """HỢP ĐỒNG TƯ VẤN QUẢN LÝ DỰ ÁN VÀ GIÁM SÁT THI CÔNG XÂY DỰNG
Số hợp đồng: 07/2026/HĐTV/THIDU-TEXO
Dự án: Khu nhà ở Thí Dụ
Nguồn vốn: Vốn đầu tư công, ngân sách nhà nước
Bên A (Chủ đầu tư): Ban Quản lý dự án Thí Dụ
Bên B (Tư vấn): Công ty Cổ phần TEXO Tư vấn và Đầu tư
#Giải thích từ ngữ và thứ tự ưu tiên hồ sơ hợp đồng
##Lỗi của Bên B là lỗi được xác định bằng biên bản hai bên hoặc kết luận của cơ quan có thẩm quyền.
#Phạm vi công việc và yêu cầu chất lượng
##Bên B giúp Chủ đầu tư tổ chức nghiệm thu, tham mưu quản lý tiến độ.
##Bên B không thẩm tra thiết kế, không phê duyệt thay Chủ đầu tư, không ký thay Chủ đầu tư.
##Nhà thầu thi công lập hồ sơ hoàn công; Bên B kiểm tra, xác nhận.
#Giá hợp đồng, tạm ứng và thanh toán
##Giá hợp đồng là 18.200.000.000 đồng. Bên A tạm ứng 30% giá hợp đồng.
##Bên A thanh toán trong vòng 07 ngày làm việc. Chậm thanh toán thì Bên A trả lãi theo lãi suất quá hạn.
##Quá 5 ngày làm việc Bên A không có ý kiến thì coi như chấp thuận.
#Thời gian thực hiện
##Khi thời gian thi công kéo dài không do lỗi của Bên B, hai bên bổ sung chi phí theo đơn giá tháng-người.
#Nhân sự
##Bên A có ý kiến về nhân sự thay thế trong 3 ngày làm việc.
#Quyền và nghĩa vụ của Bên A
##Bên A chịu trách nhiệm về tính chính xác của tài liệu cung cấp.
#Quyền và nghĩa vụ của Bên B
##Bên B có quyền tạm dừng công việc khi Bên A chậm thanh toán quá 14 ngày và chấm dứt hợp đồng khi chậm quá 45 ngày.
##Bên B giữ bản quyền tài liệu do mình lập. Bên B bảo mật thông tin trong 24 tháng sau thanh lý.
#Phạt vi phạm và bồi thường
##Tổng mức phạt không quá 5% giá trị phần nghĩa vụ bị vi phạm.
##Bên B chỉ bồi thường thiệt hại trực tiếp, không bồi thường thiệt hại gián tiếp. Tổng trách nhiệm bồi thường không vượt quá 50% giá hợp đồng.
#Tạm dừng, chấm dứt hợp đồng, bất khả kháng
##Khi chấm dứt hợp đồng, Bên A thanh toán giá trị công việc đã thực hiện và chi phí giải thể.
#Luật áp dụng, giải quyết tranh chấp
##Tranh chấp giải quyết tại Trung tâm Trọng tài Quốc tế Việt Nam (VIAC). Bản tiếng Việt được ưu tiên áp dụng."""

ANH = """CONSULTANCY SERVICES AGREEMENT FOR CONSTRUCTION SUPERVISION
Contract No: 03/2026/SAMPLE-TEXO
Project: Sample Logistics Hub
The Employer: Sample Development Pte. Ltd.
The Consultant: TEXO Consulting and Investment JSC
WHEREAS the Employer wishes to appoint the Consultant and the Consultant agrees to provide the services under this Agreement;
DEFINITIONS AND INTERPRETATION
1.1 In this Agreement the words and expressions shall have the meanings assigned to them in the General Conditions and the Particular Conditions.
SCOPE OF SERVICES
2.1 The scope of services shall be including but not limited to the services listed in Appendix 1.
2.2 The Consultant shall use its best endeavours to perform the Services to the highest standards.
PAYMENT
3.1 The Employer shall pay each invoice within 45 days and may withhold any payment and set-off any amount.
INDEMNITY AND LIABILITY
4.1 The Consultant shall indemnify and hold harmless the Employer against all losses and damages including indirect or consequential losses.
4.2 The Consultant shall maintain professional indemnity insurance for six years.
TERMINATION
5.1 The Employer may terminate this Agreement at any time without giving any reason.
5.2 The Employer may assign or novate this Agreement at its absolute discretion.
INTELLECTUAL PROPERTY
6.1 The copyright in all documents shall vest in the Employer.
GOVERNING LAW AND LANGUAGE
7.1 In case of discrepancy the English version shall prevail."""


def lam(ten, chu, tu_dong):
    doc = Document()
    doc.styles["Normal"].font.name = "Times New Roman"
    if tu_dong:
        danh_so(doc)
    n = [0, 0, 0]
    for l in chu.split("\n"):
        cap = len(l) - len(l.lstrip("#")) - 1
        l = l.lstrip("#")
        if cap < 0:
            doan(doc, l)
        elif tu_dong:
            doan(doc, l, cap)
        else:
            n[cap] += 1
            n[cap + 1:] = [0] * (2 - cap)
            doan(doc, [f"Điều {n[0]}. ", f"{n[0]}.{n[1]}. ", f"{chr(96 + n[2])}) "][cap] + l)
    doc.save(os.path.join(RA, ten))


if __name__ == "__main__":
    os.makedirs(RA, exist_ok=True)
    lam("HD_mau_TVGS_bat_loi.docx", TVGS, True)
    lam("HD_mau_QLDA_TVGS_can_bang.docx", CAN_BANG, False)
    lam("HD_mau_tieng_Anh.docx", ANH, False)
    print("Đã tạo mẫu trong", RA)
