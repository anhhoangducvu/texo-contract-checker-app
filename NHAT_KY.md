# Nhật ký – Rà soát hợp đồng tư vấn

## 25/12/2026 – bản 3.1 (tối)
- Căn cứ của bộ quy tắc tự đối chiếu kho pháp lý dùng chung; kho đổi thì kết quả đổi theo, không chờ sửa mã.
- Cập nhật kho: NĐ 13/2023, 50/2021, 10/2021 hết hiệu lực; NĐ 220/2026, QĐ 1040 còn hiệu lực; thêm Bộ luật Dân sự, Luật Thương mại, Bộ luật Lao động, Luật 27/2026/QH16, Luật 91/2025, NĐ 356/2025, NĐ 67/2023, Luật Ngân sách nhà nước 59/2026.
- Điểm mới: Luật 27/2026/QH16 bãi bỏ trần phạt 8% của Luật Thương mại với hợp đồng ký từ 01/01/2028. Đề xuất đàm phán đổi thành ghi thẳng mức trần vào hợp đồng.
- Thêm `ra_soat_hd.py` (dòng lệnh). Skill `texo-kiemtra-hopdong` mang theo toàn bộ app, dựng lại bằng `dung_lai.py`.

## 25/12/2026 – bản 3.0
**Vì sao làm lại:** bản 2.1 lấy tri thức của skill từ tháng 6/2026, còn ghi mẫu TT 02/2023 "bắt buộc", dẫn NĐ 37/2015, NĐ 13/2023, trần phạt theo Điều 146 luật cũ.

**Đã đổi**
- Bộ quy tắc viết lại theo skill `texo-kiemtra-hopdong` bản 23/12/2026: mẫu QĐ 1040/QĐ-BXD, vị thế đàm phán TEXO, mục hậu kiểm. 42 quy tắc rủi ro, 10 điều khoản bảo vệ, 21 chủ đề.
- Sửa lỗi báo ngược của bản cũ: có lãi chậm thanh toán lại bị báo thiếu; chỉ cần có chữ "terminate", "chuyển nhượng" là bị cờ; nghĩa vụ của Bên A bị tính cho Bên B; câu "không thẩm tra thiết kế" bị cờ đỏ.
- Vị trí từng điểm (Khoản, trang); đọc được số điều tự động của Word; bỏ mục lục.
- Bỏ giới hạn cắt hợp đồng ở 60.000 ký tự khi gửi AI (nay 400.000, cắt thì báo trong báo cáo); đối chiếu lại trích dẫn và căn cứ của AI.
- Khóa AI: không còn lưu ra tệp trên Streamlit Cloud; khóa Gemini không còn nằm trong địa chỉ gọi.
- Giao diện, trang đăng nhập, bộ cài, kho pháp lý dùng chung giống app Rà soát căn cứ pháp lý. Báo cáo Word theo bố cục của skill.

**Dọn thư mục:** bản 2.1 nằm trong `_TAI_LIEU_CU/ban_2.1`; tệp tạm nằm trong `_CHO_XOA`, xem xong có thể xóa.

**Đã thử:** 4 hợp đồng mẫu tự soạn (Word, PDF, tiếng Anh), lớp AI giả lập, giao diện khổ máy tính và điện thoại. **Chưa thử:** tệp .bat trên Windows, AI bằng khóa thật, hợp đồng thật.

## Trăn trở, đề xuất chờ duyệt
- TT 02/2023/TT-BXD vẫn chưa có nguồn chính thức nói rõ còn hay hết hiệu lực; kho để "Chưa xác định".
- Phần thẩm tra trong tài liệu nền còn số điều của luật, nghị định cũ, đã ghi rõ chỉ dùng cho hợp đồng trước 01/7/2026; cần tra số điều mới trong NĐ 217/2026, 206/2026.
- Báo cáo từ app không chèn ảnh chữ ký vì nhiều người dùng chung.
