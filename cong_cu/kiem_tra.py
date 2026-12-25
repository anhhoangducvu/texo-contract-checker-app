# -*- coding: utf-8 -*-
"""Rà soát thử hợp đồng mẫu và lập báo cáo, để chắc công cụ chạy được trên máy này."""
import os
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)

try:
    import streamlit
    if tuple(int(x) for x in streamlit.__version__.split(".")[:2]) < (1, 40):
        raise RuntimeError(f"Streamlit {streamlit.__version__} quá cũ, cần từ 1.40")
    from core import bao_cao, doc_hop_dong, kho_phap_ly, ra_soat

    kho, mau, n = kho_phap_ly.tai(truc_tuyen=False), os.path.join(GOC, "tests", "samples"), 0
    for t in sorted(os.listdir(mau)):
        with open(os.path.join(mau, t), "rb") as f:
            kq = ra_soat.ra_soat(doc_hop_dong.doc(t, f.read()), kho)
        if len(bao_cao.lap(kq)) < 20000 or ("bat_loi" in t and ra_soat.dem(kq)["do"] < 10):
            raise RuntimeError(f"kết quả rà soát mẫu {t} không đúng")
        n += 1
    print(f"Chạy tốt: rà soát {n} hợp đồng mẫu, lập được báo cáo Word; kho pháp lý có {kho['so_co']} văn bản.")
except Exception as e:  # noqa
    print(f"Chưa chạy được: {type(e).__name__}: {e}")
    sys.exit(1)
