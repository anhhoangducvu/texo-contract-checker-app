# Rà soát hợp đồng tư vấn – bản 3.1

Tìm điểm bất lợi cho đơn vị tư vấn (Bên B) trong hợp đồng TVGS, QLDA, QLDA kết hợp TVGS, thẩm tra, kiểm định, khảo sát, thiết kế; so với mức đàm phán của TEXO; xuất báo cáo Word chuẩn Phòng Kỹ thuật.

## Dùng trên máy Windows

| Tệp | Khi nào bấm |
|---|---|
| `1_CAI_DAT.bat` | Một lần trên mỗi máy. Dùng Python chung của máy, chỉ cài thư viện còn thiếu. |
| `2_MO_CONG_CU.bat` | Mỗi lần dùng. Trình duyệt tự mở; đóng cửa sổ nhỏ dưới thanh tác vụ là tắt công cụ. |

Mật khẩu mặc định: `texo2026`.

## Công cụ làm gì

1. Đọc Word (kể cả số điều đánh tự động, ghi chú, bản còn đánh dấu chỉnh sửa) và PDF có lớp chữ.
2. Nhận diện vai trò tư vấn, nguồn vốn, thời điểm ký. Người dùng sửa lại được.
3. Quét bộ quy tắc: điểm bất lợi, điều khoản bảo vệ còn thiếu, số liệu tạm ứng, bảo đảm, thanh toán, phạt, bảo mật so với mức của TEXO, đủ 21 chủ đề. Mỗi điểm có vị trí, câu trích, căn cứ, đề xuất.
4. Tách điểm **pháp lý** (phải sửa dù đã chấp nhận điều kiện thương mại) và điểm **thương mại** (Lãnh đạo quyết định).
5. Đối chiếu văn bản hợp đồng viện dẫn với kho pháp lý dùng chung.
6. Tùy chọn: AI đọc toàn văn trên nền bộ quy tắc. Trích dẫn của AI được so lại với nguyên văn hợp đồng.

## Kho pháp lý dùng chung

- Bản chuẩn: Google Sheets "Kho phap ly dung chung", cùng kho với app Rà soát căn cứ pháp lý và bộ đề cương. Mở công cụ là tự lấy dữ liệu mới, mất mạng thì dùng bản lưu `du_lieu/kho_phap_ly.csv`.
- Kho quyết định hai việc: tình trạng văn bản hợp đồng viện dẫn, và căn cứ trong chính bộ quy tắc. Kho báo một căn cứ hết hiệu lực thì kết quả tự ghi văn bản thay thế và thanh bên báo cần cập nhật bộ quy tắc.

## Dùng bằng dòng lệnh

`python ra_soat_hd.py "hop dong.docx" --ra bao_cao.docx` cho cùng kết quả với giao diện. Skill `texo-kiemtra-hopdong` gọi lệnh này.

## Giới hạn

- Bộ quy tắc nhận theo mẫu câu: có thể bỏ sót cách diễn đạt lạ hoặc báo nhầm. Người rà soát phải đọc lại hợp đồng gốc.
- Không đọc PDF ảnh quét, Word cũ (.doc); không cộng lại bảng giá.
- Báo cáo không thay ý kiến luật sư.

## Đưa lên Streamlit Cloud

1. **Dùng kho GitHub riêng tư.** `core/quy_tac.py`, `core/ra_soat.py`, `du_lieu/tri_thuc/mau_TEXO_2026.md` có mức nhượng tối đa của TEXO khi đàm phán, không để đối tác xem được.
2. Đưa lên toàn bộ thư mục, trừ `_TAI_LIEU_CU`, `_CHO_XOA` (đã khai trong `.gitignore`).
3. Trên <https://share.streamlit.io>, tạo ứng dụng với tệp chính `app.py`; trong Secrets đặt `APP_PASSWORD = "mật khẩu mới"`.

Trên Streamlit Cloud, khóa AI chỉ giữ trong phiên. Nút lưu khóa chỉ có khi mở bằng `2_MO_CONG_CU.bat`.

## Cập nhật

| Cần sửa | Sửa ở đâu |
|---|---|
| Thêm, sửa điểm rủi ro | `core/quy_tac.py`, thêm câu mẫu vào `tests/test_quy_tac.py`, đổi `NGAY_QUY_TAC` trong `core/phien_ban.py` |
| Mức đàm phán của TEXO | `du_lieu/tri_thuc/mau_TEXO_2026.md` và hàm `so_lieu` trong `core/ra_soat.py` |
| Tài liệu nền cho AI | `du_lieu/tri_thuc/`, chép từ skill `texo-kiemtra-hopdong` bằng `dung_lai.py`; sửa ở skill, không sửa ở đây |
| Hiệu lực văn bản | Google Sheets "Kho phap ly dung chung"; công cụ tự lấy khi mở |
| Mẫu báo cáo | `core/bao_cao.py` |

Sửa xong chạy `python tests/test_quy_tac.py`.

Người xây dựng: Hoàng Đức Vũ – Phòng Kỹ thuật, Công ty CP TEXO Tư vấn và Đầu tư.
