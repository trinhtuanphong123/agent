"""Đổi file Excel đã gắn nhãn thành du_lieu/b/labels.csv: cột text, label như bài gốc, thêm stt và ngay.

    python chuyen_nhan.py

Đọc theo tên cột nên chèn thêm cột (ví dụ bản dịch) không sao. Bỏ dòng có bo_di = x.
"""
import sys
from pathlib import Path

import pandas as pd

DL = Path(__file__).resolve().parent / "du_lieu"
sys.stdout.reconfigure(encoding="utf-8")
b = pd.read_excel(DL / "enron_can_gan_nhan.xlsx", sheet_name="email")
b = b[b.bo_di.isna()]
b["label"] = b.label.astype("string").str.strip().str.lower()
sai = b[~b.label.isin(["file", "act", "judge"]).fillna(False)]
if len(sai):
    sys.exit(f"Chưa có nhãn hợp lệ ở stt: {sai.stt.tolist()}")
ra = DL / "b" / "labels.csv"
ra.parent.mkdir(exist_ok=True)
b[["text", "label", "stt", "ngay"]].to_csv(ra, index=False, encoding="utf-8")
print(len(b), b.label.value_counts().to_dict(), "->", ra)
