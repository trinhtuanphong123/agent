"""Ghép mọi trang bài học thành một trang đọc liền mạch: index.html ở gốc repo.

Chạy: python ghep_trang.py
Các trang trong <module>/noi-dung/ là bản gốc. Không sửa index.html bằng tay; sửa trang gốc rồi chạy lại.
"""
import html
import posixpath
import re
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent
RA = GOC / "index.html"
MAU = "evals/noi-dung/index.html"  # lấy phần <style> chung từ trang này

# (mã, tên, đoạn nối từ module trước, [(mã trang, nhãn trên mục lục, file)])
MODULE = [
    ("m0", "Introduction", """Phần này đưa ra bản đồ của cả khoá. Một agent là một vòng lặp quanh model, và hệ thống bao quanh nó
có năm lớp là context, loop, gate, harness và evals. Năm module sau lần lượt đi vào từng lớp.""", [
        ("ly-thuyet", "Bản đồ cả khoá", "introduction/noi-dung/index.html"),
    ]),
    ("m1", "Context", """Trong mỗi vòng lặp, model chỉ biết những gì được gửi cho nó ở lần gọi đó. Vì vậy lớp đầu tiên cần xem là
context: model đọc phần được gửi như thế nào, và mỗi thông tin nên được đặt ở đâu.""", [
        ("ly-thuyet", "Lý thuyết", "context/noi-dung/index.html"),
        ("lab1-2", "Lab 1–2", "context/noi-dung/lab/lab1-2.html"),
        ("lab3", "Lab 3", "context/noi-dung/lab/lab3.html"),
        ("cache-90", "Đọc thêm: prompt caching", "context/noi-dung/doc-them/prompt-caching-90.html"),
        ("tool-1000", "Đọc thêm: 1.000 tool", "context/noi-dung/doc-them/agent-1000-tools.html"),
        ("lab4", "Lab 4", "context/noi-dung/lab/lab4.html"),
    ]),
    ("m2", "Loop", """Context quyết định model thấy gì trong một lần gọi, còn một agent thường cần nhiều lần gọi nối tiếp nhau.
Lab 4 ở trên cho thấy một phần khó của việc đó là biết khi nào nên dừng. Module này bàn về việc ai chọn bước tiếp theo,
ai chấm là đã xong, và điều gì buộc vòng lặp kết thúc.""", [
        ("ly-thuyet", "Lý thuyết", "loop/noi-dung/index.html"),
        ("lab1", "Lab 1", "loop/noi-dung/lab/lab1.html"),
        ("lab2", "Lab 2", "loop/noi-dung/lab/lab2.html"),
        ("lab3", "Lab 3", "loop/noi-dung/lab/lab3.html"),
    ]),
    ("m3", "Gate", """Hệ xử lý cảnh báo ở module Loop có một bộ lọc đứng trước, nên những ca quen thuộc được đóng mà không cần gọi
model. Module này xem kỹ lớp đứng trước đó: việc nào giao được cho một cách quyết định rẻ hơn, và khi nào nó nên chuyển việc
lên model lớn.""", [
        ("ly-thuyet", "Lý thuyết", "gate/noi-dung/index.html"),
        ("lab1", "Lab 1", "gate/noi-dung/lab/lab1.html"),
        ("lab2", "Lab 2", "gate/noi-dung/lab/lab2.html"),
        ("lab3", "Lab 3", "gate/noi-dung/lab/lab3.html"),
    ]),
    ("m4", "Harness", """Ba module trước nói về việc model thấy gì, đi tiếp thế nào và được gọi khi nào. Khi agent bắt đầu sửa file và
chạy lệnh, bạn còn cần quyết định nó được chạm tới những gì, và điều gì vẫn bảo vệ hệ thống khi nó làm sai. Đó là việc của
harness.""", [
        ("ly-thuyet", "Lý thuyết", "harness/noi-dung/index.html"),
        ("dung-harness", "Cách dựng một harness", "harness/noi-dung/doc-them/dung-harness.html"),
        ("lab1", "Lab 1", "harness/noi-dung/lab/lab1.html"),
        ("lab2", "Lab 2", "harness/noi-dung/lab/lab2.html"),
    ]),
    ("m5", "Evals", """Các lab ở những module trước đều dựa vào số đo để kết luận một thay đổi có ích hay không. Kết luận đó chỉ đúng khi
cách đo đúng, nên module cuối xem lại chính dụng cụ đo: nó chấm cái gì, ai chấm, và chấm trên những ca nào.""", [
        ("ly-thuyet", "Lý thuyết", "evals/noi-dung/index.html"),
        ("lab1", "Lab 1", "evals/noi-dung/lab/lab1.html"),
        ("lab2", "Lab 2", "evals/noi-dung/lab/lab2.html"),
        ("lab3", "Lab 3", "evals/noi-dung/lab/lab3.html"),
    ]),
]

THE = re.compile(r"<[a-zA-Z][^<>]*>")
canh_bao = []


def doc(f):
    return (GOC / f).read_text(encoding="utf-8")


def styles(s):
    return re.findall(r"<style[^>]*>(.*?)</style>", s, re.S)


def chu(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


def doi_link(href, file, ma, ma_trang):
    """Link sang trang khác trong bộ thành link nội bộ; link file khác thì tính lại từ gốc repo."""
    if re.match(r"[a-z]+:|//", href):
        return href
    duong, _, neo = href.partition("#")
    if not duong:
        return f"#{ma}--{neo}" if neo and neo != "top" else f"#{ma}"
    dich = posixpath.normpath(posixpath.join(posixpath.dirname(file), duong))
    if dich in ma_trang:
        return f"#{ma_trang[dich]}--{neo}" if neo else f"#{ma_trang[dich]}"
    if not (GOC / dich).exists():
        canh_bao.append(f"{file}: link hỏng {href}")
    return dich + (f"#{neo}" if neo else "")


def doi_the(the, file, ma, ma_trang):
    the = re.sub(r'(\sid=")([^"]+)"', rf'\1{ma}--\2"', the)
    the = re.sub(r"url\(#([^)]+)\)", rf"url(#{ma}--\1)", the)
    the = re.sub(r'(\s(?:for|aria-labelledby|aria-describedby|aria-controls)=")([^"]+)"',
                 lambda m: m[1] + " ".join(f"{ma}--{x}" for x in m[2].split()) + '"', the)
    the = re.sub(r'(\s(?:xlink:)?href=")([^"]*)"',
                 lambda m: m[1] + doi_link(m[2], file, ma, ma_trang) + '"', the)
    return the


def ghep_trang(ma, nhan, file, ma_trang):
    s = doc(file)
    bai = re.search(r"<article[^>]*>(.*)</article>", s, re.S)[1]
    bai = re.sub(r"<script.*?</script>\s*", "", bai, flags=re.S)  # chạy cùng các script khác ở cuối trang
    bai = THE.sub(lambda m: doi_the(m[0], file, ma, ma_trang), bai)
    muc = [(f"{ma}--{h}", "con" if con else "sub", chu(t)) for con, h, t in
           re.findall(r'<a (class="sub" )?href="#([^"]+)">(.*?)</a>', re.search(r'<nav class="toc".*?</nav>', s, re.S)[0], re.S)]
    rieng = "\n".join(styles(s)[1:])
    css = f"#{ma}{{{rieng}}}" if rieng else ""
    # Bỏ script đổi nền ở <head>; phần còn lại chạy trong phạm vi của trang này.
    js = "\n".join(re.findall(r"<script(?![^>]*\ssrc=)[^>]*>(.*?)</script>", s[s.index("<body"):], re.S))
    js = re.sub(r"(\.id\s*[!=]==?\s*')([^']+)'", rf"\1{ma}--\2'", js)
    return bai, muc, css, f"(function(document){{\n{js}\n}})(phamVi('{ma}'));"


CSS_CHUNG = """
    /* Riêng cho trang ghép */
    .lede{font-size:19px;color:var(--soft);margin-bottom:20px}
    .layout{grid-template-columns:260px minmax(0,1fr)}
    .reader{min-width:0}
    .reader a.ext{overflow-wrap:anywhere}
    .reader + .reader,.mo-module + .reader{margin-top:22px}
    .mo-module{max-width:var(--w);margin:64px auto 26px;scroll-margin-top:72px}
    .mo-module h2{font:700 30px/1.2 var(--serif);letter-spacing:-.01em;margin-bottom:10px}
    .mo-module p{color:var(--soft)}
    .dau{max-width:var(--w);margin:20px auto 0}
    .dau h1{font:700 clamp(30px,3.6vw,42px)/1.12 var(--serif);letter-spacing:-.02em;margin-bottom:14px}
    .reader{scroll-margin-top:72px}
    nav.toc summary{cursor:pointer;color:var(--ink);padding:7px 0;list-style:none}
    nav.toc summary::-webkit-details-marker{display:none}
    nav.toc summary::before{content:"+";display:inline-block;width:16px;color:var(--faint)}
    nav.toc details[open]>summary::before{content:"\\2212"}
    nav.toc a.con{padding-left:34px;color:var(--faint);font-size:12px}
    nav.toc .muc{display:none}
    nav.toc a.active + .muc{display:block}
    nav.toc .muc a.dang{color:var(--accent);border-left-color:var(--accent)}
    @media (max-width:960px){.layout{grid-template-columns:minmax(0,1fr)} nav.toc.open{position:sticky;top:60px;z-index:10;max-height:70vh}}
    @media print{header.top,nav.toc{display:none}.layout{display:block}.reader{box-shadow:none;border:0;padding:0}}
"""

JS_CHUNG = """
  const root = document.documentElement, themeBtn = document.getElementById('btn-theme');
  const isDark = () => root.dataset.theme ? root.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  const syncIcon = () => { themeBtn.textContent = isDark() ? '☀' : '☾'; };
  syncIcon();
  themeBtn.addEventListener('click', () => {
    root.dataset.theme = isDark() ? 'light' : 'dark';
    localStorage.setItem('m0-theme', root.dataset.theme);
    syncIcon();
  });

  const toc = document.getElementById('toc'), tocBtn = document.getElementById('btn-toc'), crumb = document.getElementById('crumb');
  tocBtn.addEventListener('click', () => tocBtn.setAttribute('aria-expanded', toc.classList.toggle('open')));
  toc.addEventListener('click', e => { if (e.target.closest('a')) { toc.classList.remove('open'); tocBtn.setAttribute('aria-expanded', false); } });
  const trang = [...toc.querySelectorAll('a.trang')].map(a => ({
    a, o: document.querySelector(a.hash), module: a.closest('details'),
    muc: [...a.nextElementSibling.querySelectorAll('a')].map(b => ({ a: b, o: document.getElementById(b.hash.slice(1)) }))
  }));
  let dang = null, cho = false;
  function capNhat() {
    cho = false;
    let t = trang[0];
    for (const x of trang) { if (x.o.getBoundingClientRect().top < 140) t = x; else break; }
    if (t !== dang) {
      if (dang) { dang.a.classList.remove('active'); dang.muc.forEach(x => x.a.classList.remove('dang')); }
      if (!dang || dang.module !== t.module) { if (dang) dang.module.open = false; t.module.open = true; }
      t.a.classList.add('active');
      crumb.textContent = t.module.querySelector('summary').textContent + ' / ' + t.a.textContent;
      dang = t;
      const a = t.a.getBoundingClientRect(), k = toc.getBoundingClientRect();
      if (a.top < k.top || a.bottom > k.bottom) toc.scrollTop += a.top - k.top - 40;
    }
    let m = null;
    for (const x of t.muc) if (x.o && x.o.getBoundingClientRect().top < 140) m = x;
    t.muc.forEach(x => x.a.classList.toggle('dang', x === m));
  }
  addEventListener('scroll', () => { if (!cho) { cho = true; requestAnimationFrame(capNhat); } }, { passive: true });
  capNhat();
"""

# Script của từng trang gốc tìm phần tử theo id cũ. Đối tượng này đưa nó về đúng phần của trang đó,
# còn nút đổi nền và mục lục thì trang ghép tự lo nên trả về phần tử rỗng.
JS_PHAM_VI = """
  function phamVi(ma) {
    const goc = document.getElementById(ma), rong = { 'btn-theme': 1, 'btn-toc': 1, toc: 1 };
    return {
      documentElement: document.documentElement,
      createElement: t => document.createElement(t),
      getElementById: id => rong[id] ? document.createElement('div') : document.getElementById(ma + '--' + id),
      querySelector: q => goc.querySelector(q),
      querySelectorAll: q => goc.querySelectorAll(q)
    };
  }
"""


def main():
    ma_trang = {f: f"{m}-{t}" for m, _, _, ds in MODULE for t, _, f in ds}
    co = {p.relative_to(GOC).as_posix() for p in GOC.glob("*/noi-dung/**/*.html")}
    canh_bao.extend(f"chưa có trong danh sách MODULE: {f}" for f in sorted(co - set(ma_trang)))

    than, mucluc, css, js = [], [], [], []
    for i, (m, ten, noi, ds) in enumerate(MODULE):
        than.append(f'<section class="mo-module" id="{m}">\n<h2>Module {i}: {ten}</h2>\n<p>{noi}</p>\n</section>')
        mucluc.append(f"<details><summary>{i}. {ten}</summary>")
        for t, nhan, f in ds:
            ma = f"{m}-{t}"
            bai, muc, c, j = ghep_trang(ma, nhan, f, ma_trang)
            than.append(f'<section class="reader" id="{ma}"><article class="prose">{bai}</article></section>')
            mucluc.append(f'<a class="trang" href="#{ma}">{html.escape(nhan)}</a><div class="muc">'
                          + "".join(f'<a class="{lop}" href="#{h}">{x}</a>' for h, lop, x in muc) + "</div>")
            css.append(c)
            js.append(j)
        mucluc.append("</details>")

    s = doc(MAU)
    dau = s[s.index("<head>"):s.index("<style>")]
    dau = re.sub(r"<title>.*?</title>", "<title>Agent engineering: đọc liền cả khoá</title>", dau)
    trang = f"""<!DOCTYPE html>
<!-- File sinh tự động bởi ghep_trang.py. Đừng sửa ở đây; sửa trang trong <module>/noi-dung/ rồi chạy lại. -->
<html lang="vi">
{dau}<style>{styles(s)[0]}{CSS_CHUNG}
{chr(10).join(css)}</style>
</head>
<body>
<header class="top">
  <a class="brand" href="#top">[[ agent <span>engineering</span> ]]</a>
  <div class="crumb" id="crumb"></div>
  <button class="tbtn" id="btn-toc" aria-expanded="false"><span>&#8801;</span><span class="lbl">Mục lục</span></button>
  <button class="tbtn" id="btn-theme" aria-label="Đổi nền sáng / tối">&#9790;</button>
</header>
<div class="layout" id="top">
  <nav class="toc" id="toc" aria-label="Mục lục">
    <div class="toc-h">Mục lục</div>
    {chr(10).join(mucluc)}
  </nav>
  <main>
    <div class="dau"><h1>Agent engineering: năm lớp quanh một model</h1></div>
    {chr(10).join(than)}
  </main>
</div>
<script>{JS_PHAM_VI}</script>
{chr(10).join(f'<script>{x}</script>' for x in js)}
<script>{JS_CHUNG}</script>
</body>
</html>
"""
    ids = re.findall(r'\sid="([^"]+)"', "".join(THE.findall(re.sub(r"<script.*?</script>", "", trang, flags=re.S))))
    trung = {x for x in ids if ids.count(x) > 1}
    canh_bao.extend(f"id trùng: {x}" for x in sorted(trung))
    canh_bao.extend(f"neo không tồn tại: #{x}" for x in sorted(set(re.findall(r'href="#([^"]+)"', trang)) - set(ids)))
    RA.write_text(trang, encoding="utf-8", newline="\n")
    print(f"{RA.name}: {sum(len(d[3]) for d in MODULE)} trang, {len(trang.encode()) // 1024} KB")
    for c in canh_bao:
        print("  !", c)
    sys.exit(1 if canh_bao else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
