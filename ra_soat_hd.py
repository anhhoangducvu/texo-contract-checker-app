# -*- coding: utf-8 -*-
"""Rà soát hợp đồng bằng dòng lệnh, cùng lõi với giao diện, không cần AI.

  python ra_soat_hd.py "hop dong.docx" --ra bao_cao.docx --json ket_qua.json --nhap data.json
      --kho   tệp kho pháp lý đã tải về (.json đọc từ Google Sheets, hoặc .csv); không ghi thì tự lấy kho trực tuyến
      --nhap  bản nháp data.json cho scripts/gen_report.js của skill, để người rà soát sửa, bổ sung rồi mới dựng báo cáo
      --von cong|tu   --vai-tro TVGS,QLDA   --truoc-7-2026   (khi nhận diện tự động chưa đúng)

Người xây dựng: Hoàng Đức Vũ – Phòng Kỹ thuật, Công ty CP TEXO Tư vấn và Đầu tư."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import doc_hop_dong, vai_tro  # noqa: E402
from core import kho_phap_ly as KHO  # noqa: E402
from core import ra_soat as RS  # noqa: E402
from core.quy_tac import DO, XANH  # noqa: E402


def nhap(kq):
    """Đổi kết quả sang cấu trúc reference/report_data_schema.md của skill."""
    tt, bc, vt = kq["tt"], kq["bc"], lambda p: ", ".join(dict.fromkeys(c["vt"] for c in p["cho"][:4])) or "Không có"
    ph = kq["phat_hien"]
    return {
        "sub": " · ".join(x for x in (tt.get("du_an", "")[:max(8, 48 - len(tt.get("so_hd", "")))].strip(), tt.get("so_hd", "")) if x), "title_type": f"Hợp đồng {kq['vt']['ten']} – góc nhìn đơn vị tư vấn (Bên B)", "title_project": tt.get("du_an", ""),
        "summary": kq["tom_tat"],
        "meta": [[ten, tt.get(k, "CẦN ĐIỀN")] for k, ten in RS.TEN_TRUONG.items()] + [["Nguồn vốn", bc["von"]], ["Vai trò tư vấn", kq["vt"]["ten"]], ["Ngôn ngữ, kết cấu", ", ".join(bc["ngon_ngu"]) + "; " + bc["ket_cau"]]],
        "red": [[f"{p['ten']} ({vt(p)})", p["van_de"], p["de_xuat"]] for p in ph if p["muc"] == DO],
        "liability": [[x["nd"], f"{x['hd']} ({x['vt']})", x["luat"], "–", x["toi_thieu"], x["muc"]] for x in kq["so_lieu"]],
        "green": [[x["vt"], f"{x['ten']}. {x['nd']}"] for x in kq["co_loi"]],
        "topics": [[(f"{c['so']}. " if c["so"] <= 21 else "") + c["ten"], c["vt"], c["van_de"], c["muc"] if c["muc"] in "🔴🟠🟢" else XANH, c["de_xuat"]] for c in kq["chu_de"]],
        "priority": [[f"{p['ten']} ({vt(p)})", "Phải đạt" if p["muc"] == DO else "Nên đạt", p["muc"]] for p in ph],
        "notes": kq["ghi_chu"] + [f"{v['ten']}: {v['tt'].lower()}. {v['ghi']} (kho pháp lý cập nhật ngày {kq['ngay_kho']})" for v in kq["van_ban"] if v["tt"] != KHO.CON],
    }


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("hop_dong")
    a.add_argument("--ra"); a.add_argument("--json"); a.add_argument("--nhap"); a.add_argument("--kho")
    a.add_argument("--von", choices=["cong", "tu"]); a.add_argument("--vai-tro"); a.add_argument("--truoc-7-2026", action="store_true", default=None)
    a = a.parse_args()
    if a.kho:
        KHO.BAN_LUU = a.kho
    kho = KHO.tai(truc_tuyen=not a.kho)
    vt = [x.strip().upper() for x in a.vai_tro.split(",")] if a.vai_tro else None
    if vt and set(vt) - set(vai_tro.VAI_TRO):
        sys.exit("Vai trò nhận: " + ", ".join(vai_tro.VAI_TRO))
    f = Path(a.hop_dong)
    try:
        hd = doc_hop_dong.doc(f.name, f.read_bytes())
    except (OSError, ValueError) as e:
        sys.exit(f"Không đọc được hợp đồng: {e}")
    kq = RS.ra_soat(hd, kho, vt, {"cong": RS.CONG, "tu": RS.TU}.get(a.von), a.truoc_7_2026)
    print(f"{f.name}: {kq['vt']['ten']} | {kq['bc']['von']} | {kq['bc']['ket_cau']}\n{kq['tom_tat']}\n")
    for p in kq["phat_hien"]:
        print(p["muc"], {"PL": "Pháp lý", "TM": "Thương mại"}[p["nhom"]], f"[{p['cd']}]", p["ten"], "|", ", ".join(dict.fromkeys(c["vt"] for c in p["cho"])) or "không có trong HĐ")
    for v in kq["van_ban"]:
        print(v["nhan"], v["ten"], "|", v["ghi"])
    for g in kq["ghi_chu"]:
        print("-", g)
    het, thieu = RS.kiem_tra_can_cu(kho)
    print(f"Kho pháp lý: {kho['nguon']}, {kho['so_co']} văn bản, cập nhật {kho['ngay']}. Căn cứ của bộ quy tắc: hết hiệu lực {het or 'không có'}; kho chưa có {thieu or 'không có'}")
    if a.json:
        Path(a.json).write_text(json.dumps({**kq, "doan": hd["doan"]}, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.nhap:
        Path(a.nhap).write_text(json.dumps(nhap(kq), ensure_ascii=False, indent=1), encoding="utf-8")
    if a.ra:
        from core import bao_cao
        Path(a.ra).write_bytes(bao_cao.lap(kq))
    for x in (a.json, a.nhap, a.ra):
        if x:
            print("Đã ghi", x)


if __name__ == "__main__":
    main()
