"""Mười nhãn, khớp từ 8 trở lên: phân biệt được judge tốt với judge kém không?  python moc.py    $0, tính chính xác."""
import sys
from math import comb

sys.stdout.reconfigure(encoding="utf-8")


def pmf(n, p):
    return [comb(n, k) * p**k * (1 - p)**(n - k) for k in range(n + 1)]


def qua(sai, dung, bat, oan, moc):
    """P(số bài khớp >= moc) khi lô có `sai` bài sai, `dung` bài đúng."""
    a, b = pmf(sai, bat), pmf(dung, 1 - oan)
    return sum(x * y for i, x in enumerate(a) for j, y in enumerate(b) if i + j >= moc)


def duoi(n, p, k):
    """P(X >= k)"""
    return sum(pmf(n, p)[k:])


GAT, TOT, VUA = (6 / 66, 0.0), (0.9, 0.1), (0.6, 0.1)   # (bắt bài sai, từ chối oan)

if __name__ == "__main__":
    print("P(đạt 8/10) theo số bài sai trong 10 nhãn")
    print(f"{'bài sai':<10}{'gật hết':<10}{'judge cũ':<10}{'60%/10%':<10}{'90%/10%':<10}")
    for s in range(6):
        print(f"{s:<10}" + "".join(f"{qua(s, 10 - s, *j, 8):<10.1%}" for j in ((0, 0), GAT, VUA, TOT)))
    ty = 6 / 108
    print(f"\nLấy 10 bài ngẫu nhiên từ bản khoẻ (sai {ty:.1%}): P(có <= 2 bài sai) = {sum(pmf(10, ty)[:3]):.1%}, P(không có bài sai nào) = {pmf(10, ty)[0]:.0%}")
    print("Judge khớp thật p: P(đạt 8/10):", "  ".join(f"{p:.0%}: {duoi(10, p, 8):.0%}" for p in (.5, .6, .7, .8, .9, .95)))

    print("\nChấm riêng phần bài sai: cần bao nhiêu bài sai để judge bắt 90% thường đạt, judge bắt 60% thường trượt?")
    for loi in (.2, .1, .05):
        n, k = next((n, k) for n in range(1, 300) for k in range(n + 1) if duoi(n, .9, k) >= 1 - loi and duoi(n, .6, k) <= loi)
        print(f"  nhầm mỗi phía <= {loi:.0%}: {n} bài sai, đạt khi bắt từ {k} ({duoi(n, .9, k):.0%} / {duoi(n, .6, k):.0%})")
    print("Cùng lô 5 sai + 5 đúng, đòi bắt >= 4/5 và nhận >= 4/5:",
          "  ".join(f"{t}: {duoi(5, b, 4) * duoi(5, 1 - o, 4):.0%}" for t, (b, o) in (("judge cũ", GAT), ("60/10", VUA), ("90/10", TOT))))
