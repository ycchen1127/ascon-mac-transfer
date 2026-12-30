"""Write CSV tables and a self-contained HTML report."""
import csv
import platform
from protocol import VARIANTS


def save(out, name, fields, rows):
    with (out / name).open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(fields)
        writer.writerows(rows)

def render(out, amount, rows, summary):
    status = {"accept": "接受", "invalid": "驗證失敗", "duplicate": "拒絕重複交易"}
    tests = "".join(f"<tr><td>{a[1]}</td><td>{status[a[3]]}</td><td>{status[b[3]]}</td></tr>"
                    for a,b in zip(rows[:10], rows[10:]))
    bars = ""
    for size, a, b in summary:
        peak = max(a,b)
        bars += f"<h3>{size} B</h3>"
        for i, (v, value) in enumerate(zip(VARIANTS, (a,b))):
            bars += f'<div><span>{v}</span><span><i class="s{i}" style="width:{value*100/peak:.2f}%"></i></span><b>{value:.2f} μs</b></div>'
    html = f"""<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Ascon 轉帳實驗</title>
<style>body{{font:16px/1.5 system-ui,"Microsoft JhengHei",sans-serif;color:#18334a;background:#f2f5f8;max-width:860px;margin:3vw auto;padding:0 12px}}
section,header{{background:white;border-radius:14px;margin:16px 0;padding:3% 4%}}header{{background:#11364c;color:white}}
h1,h2,h3,p{{margin:6px 0}}h1{{font-size:clamp(20px,4vw,30px)}}h2{{font-size:21px}}h3{{font-size:16px;margin-top:14px}}
table{{width:100%;border-collapse:collapse;text-align:left;font-size:clamp(12px,2vw,16px)}}td,th{{padding:7px 3px;border-bottom:1px solid #dce4eb}}
tbody tr:nth-child(6),tbody tr:nth-child(8),tbody tr:nth-child(10){{background:#def4ee}}
div{{display:grid;grid-template-columns:26% 1fr 29%;align-items:center;font-size:clamp(11px,2vw,15px);gap:5px}}
i{{display:block;height:12px;border-radius:2px}}.s0{{background:#2963a0}}.s1{{background:#008676}}b{{text-align:right}}small{{color:#466075}}</style>
<header>ASCON　/　{len(rows)} 項功能測試符合預期<h1>重送同一筆轉帳，接收端會接受嗎？</h1>Alice → Bob　｜　新臺幣 {amount:,} 元　｜　T001</header>
<section><h2>01　驗證標籤與交易編號</h2><table><thead><tr><th>情境</th><th>Ascon-Mac</th><th>Ascon-Maca</th></tr></thead>
<tbody>{tests}</tbody></table><p>綠底三列使用完全相同的轉帳與標籤。接收端只有在保留並查詢已接受的編號時，才能辨認這筆重送。</p></section>
<section><h2>02　產生一次 MAC 的時間</h2>每種長度的長條各自縮放，請在同一長度內比較。耗時越低越快。{bars}
<p><small>每組取 7 輪平均耗時的中位數。單位為微秒，未計入查重、編碼和傳輸。此處測量 Python 參考實作，無法推論硬體速度或證明安全性。</small></p></section>
<small>Python {platform.python_version()} · {platform.system()} · ascon 0.0.9 · 模擬資料</small></html>"""
    (out / "report.html").write_text(html,encoding="utf-8")
