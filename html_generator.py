#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
長線翻倍選股系統 - HTML 報告生成器
"""

import json
import os
from datetime import datetime

LIVE_QUOTE_JS = """<script>
// 即時報價：盤中每 10 秒向本機報價服務更新；連不上時保留選股日收盤價
(function () {
  if (location.protocol === 'file:' && location.pathname.includes('/data/')) {
    const s = document.createElement('script');
    s.src = 'http://127.0.0.1:8765/api/ping.js';
    s.onload = () => location.replace('http://127.0.0.1:8765/changxian/' + location.pathname.split('/').pop());
    document.head.appendChild(s);
  }
  const items = [...document.querySelectorAll('[data-live-id]')];
  if (!items.length) return;
  const bar = document.createElement('div');
  bar.style.cssText = 'position:fixed;right:12px;bottom:12px;z-index:99;padding:6px 10px;border-radius:6px;background:rgba(0,0,0,.78);color:#fff;font-size:12px';
  document.body.appendChild(bar);
  const inHours = () => {
    const n = new Date(), m = n.getHours() * 60 + n.getMinutes();
    return n.getDay() >= 1 && n.getDay() <= 5 && m >= 540 && m <= 815;
  };
  function applyQuote(card, price, pct) {
    const priceEl = card.querySelector('.price'), changeEl = card.querySelector('.change');
    if (priceEl) priceEl.textContent = price;
    if (changeEl) {
      changeEl.textContent = (pct >= 0 ? '+' : '') + pct.toFixed(2) + '%';
      changeEl.classList.toggle('positive', pct >= 0);
      changeEl.classList.toggle('negative', pct < 0);
    }
    card.dataset.price = price;
    card.dataset.change = pct.toFixed(2);
  }
  async function refresh() {
    try {
      const ids = [...new Set(items.map(e => e.dataset.liveId))].join(',');
      const r = await fetch('http://127.0.0.1:8765/api/quotes?stocks=' + encodeURIComponent(ids), {cache: 'no-store'});
      const j = await r.json();
      if (!j.ok) throw new Error(j.error || 'quote error');
      const quotes = {};
      (j.msgArray || []).forEach(q => { if (q && q.c) quotes[q.c] = q; });
      let n = 0, stamp = '';
      items.forEach(e => {
        const q = quotes[e.dataset.liveId];
        if (!q) return;
        const p = parseFloat(q.z) > 0 ? parseFloat(q.z) : parseFloat(q.pz);
        const y = parseFloat(q.y);
        if (!(p > 0) || !(y > 0)) return;
        applyQuote(e, p, (p - y) / y * 100);
        n++;
        if (q.d && q.t) { const s = q.d.slice(4, 6) + '/' + q.d.slice(6, 8) + ' ' + q.t; if (s > stamp) stamp = s; }
      });
      bar.textContent = '即時報價 ' + stamp + '（' + n + '/' + items.length + ' 檔）';
    } catch (e) {
      bar.textContent = '本機報價服務未連線，顯示選股日收盤價';
    }
  }
  refresh();
  setInterval(() => { if (inHours()) refresh(); }, 10000);
})();
</script>
"""


def generate_html_report(results, config, output_dir=None):
    """生成 HTML 報告"""
    if output_dir is None:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        output_dir = os.path.join(base_dir, "date")
    
    os.makedirs(output_dir, exist_ok=True)
    
    date_str = datetime.now().strftime("%Y%m%d")
    filename = f"{date_str}.html"
    filepath = os.path.join(output_dir, filename)
    
    # 生成股票卡片 HTML
    cards_html = ""
    for r in results:
        symbol = r["symbol"]
        name = r.get("name", symbol)
        group = r.get("group", "")
        close = r.get("close", 0)
        change = r.get("change", 0)
        passed_count = r.get("passed_count", 0)
        conds = r.get("conditions", {})
        details = r.get("details", {})
        
        change_class = "positive" if change >= 0 else "negative"
        change_sign = "+" if change >= 0 else ""
        
        # 玩股網連結
        wantgoo_url = f"https://www.wantgoo.com/stock/{symbol}/technical-chart"
        
        # 條件徽章
        cond_badges = ""
        cond_map = [
            ("c1_limit_up", "漲停", "badge-c1"),
            ("c2_gap_up", "跳空", "badge-c2"),
            ("c3_new_high", "新高+紅K", "badge-c3"),
            ("c4_volume", "量增", "badge-c4"),
        ]
        for key, label, cls in cond_map:
            active = "active" if conds.get(key) else ""
            cond_badges += f'<span class="badge {cls} {active}">{label}</span>'
        
        # 詳情
        detail_items = ""
        if details.get("limit_up_date"):
            days_ago = details.get("limit_up_days_ago", "")
            days_ago_str = f"（{days_ago}日前）" if days_ago != "" else ""
            detail_items += f'<span class="detail-item">漲停：{details["limit_up_date"]}{days_ago_str}</span>'
        if details.get("gap_date"):
            gap_after = details.get("gap_days_after_limit", "")
            gap_after_str = f"（漲停後第{gap_after}日）" if gap_after != "" else ""
            detail_items += f'<span class="detail-item">跳空：{details["gap_date"]}{gap_after_str}</span>'
        if details.get("consecutive_red"):
            detail_items += f'<span class="detail-item">連紅：{details["consecutive_red"]}根</span>'
        if details.get("volume_ratio"):
            detail_items += f'<span class="detail-item">量比：{details["volume_ratio"]}x</span>'
        
        # 評分進度條
        score_pct = (passed_count / 4) * 100
        
        cards_html += f"""
        <div class="stock-card" data-live-id="{symbol}" data-c1="{str(conds.get('c1_limit_up',False)).lower()}" 
             data-c2="{str(conds.get('c2_gap_up',False)).lower()}"
             data-c3="{str(conds.get('c3_new_high',False)).lower()}"
             data-c4="{str(conds.get('c4_volume',False)).lower()}"
             data-score="{passed_count}">
            <a href="{wantgoo_url}" target="_blank" class="card-link">
                <div class="card-header">
                    <div class="stock-info">
                        <div class="stock-code">{symbol}</div>
                        <div class="stock-name">{name}</div>
                        {f'<div class="stock-group">{group}</div>' if group else ''}
                    </div>
                    <div class="price-info">
                        <div class="price">{close}</div>
                        <div class="change {change_class}">{change_sign}{change}%</div>
                        <div class="screen-close" style="font-size:11px;opacity:.65">選股收盤 {close}</div>
                    </div>
                </div>
                <div class="score-bar">
                    <div class="score-fill" style="width:{score_pct}%"></div>
                    <span class="score-label">{passed_count}/4 條件</span>
                </div>
                <div class="badges">{cond_badges}</div>
                <div class="details">{detail_items}</div>
                <div class="view-btn">查看技術圖 →</div>
            </a>
        </div>"""
    
    if not results:
        cards_html = '<div class="no-result">目前無符合條件的股票，請調整篩選參數後重新執行。</div>'
    
    total = len(results)
    all_passed = sum(1 for r in results if r.get("passed_count", 0) == 4)
    
    html = f"""<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>長線翻倍選股 — {date_str}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@300;400;500;700;900&family=Oswald:wght@400;600;700&display=swap" rel="stylesheet">
<style>
  :root {{
    --bg: #0a0c10;
    --surface: #111318;
    --surface2: #181c24;
    --border: #1e2530;
    --accent: #f0b429;
    --accent2: #e05c2f;
    --green: #22d47a;
    --red: #f05060;
    --text: #e8eaf0;
    --muted: #6b7280;
    --c1: #f0b429;
    --c2: #7c6af5;
    --c3: #22d47a;
    --c4: #38bdf8;
  }}

  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  
  body {{
    font-family: 'Noto Sans TC', sans-serif;
    background: var(--bg);
    color: var(--text);
    min-height: 100vh;
    overflow-x: hidden;
  }}

  /* 背景紋理 */
  body::before {{
    content: '';
    position: fixed;
    inset: 0;
    background: 
      radial-gradient(ellipse 80% 60% at 20% 10%, rgba(240,180,41,0.06) 0%, transparent 60%),
      radial-gradient(ellipse 60% 50% at 80% 90%, rgba(56,189,248,0.05) 0%, transparent 50%);
    pointer-events: none;
    z-index: 0;
  }}

  .container {{ max-width: 1400px; margin: 0 auto; padding: 0 20px; position: relative; z-index: 1; }}

  /* Header */
  header {{
    padding: 40px 0 30px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 32px;
  }}

  .header-inner {{
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 20px;
    flex-wrap: wrap;
  }}

  .logo-area {{}}

  .logo-title {{
    font-family: 'Oswald', sans-serif;
    font-size: clamp(28px, 5vw, 48px);
    font-weight: 700;
    letter-spacing: 2px;
    background: linear-gradient(135deg, var(--accent) 0%, #fff8e7 50%, var(--accent2) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1;
    text-transform: uppercase;
  }}

  .logo-sub {{
    font-size: 13px;
    color: var(--muted);
    letter-spacing: 4px;
    margin-top: 8px;
    text-transform: uppercase;
  }}

  .header-meta {{
    text-align: right;
  }}

  .meta-date {{
    font-family: 'Oswald', sans-serif;
    font-size: 20px;
    color: var(--accent);
    letter-spacing: 2px;
  }}

  .meta-stats {{
    display: flex;
    gap: 24px;
    margin-top: 8px;
    justify-content: flex-end;
  }}

  .stat-item {{
    text-align: center;
  }}

  .stat-num {{
    font-family: 'Oswald', sans-serif;
    font-size: 28px;
    font-weight: 700;
    color: var(--accent);
    line-height: 1;
  }}

  .stat-label {{
    font-size: 11px;
    color: var(--muted);
    letter-spacing: 1px;
    margin-top: 3px;
  }}

  /* 篩選面板 */
  .filter-panel {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 24px;
    margin-bottom: 28px;
  }}

  .filter-title {{
    font-size: 11px;
    letter-spacing: 3px;
    color: var(--muted);
    text-transform: uppercase;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 10px;
  }}

  .filter-title::after {{
    content: '';
    flex: 1;
    height: 1px;
    background: var(--border);
  }}

  .filter-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px;
  }}

  .filter-group {{
    display: flex;
    flex-direction: column;
    gap: 6px;
  }}

  .filter-label {{
    font-size: 11px;
    color: var(--muted);
    letter-spacing: 1px;
    text-transform: uppercase;
  }}

  .filter-row {{
    display: flex;
    align-items: center;
    gap: 8px;
  }}

  .filter-checkbox {{
    display: flex;
    align-items: center;
    gap: 8px;
    cursor: pointer;
    padding: 6px 12px;
    border: 1px solid var(--border);
    border-radius: 6px;
    transition: all 0.2s;
    font-size: 13px;
    user-select: none;
  }}

  .filter-checkbox:hover {{ border-color: var(--accent); background: rgba(240,180,41,0.05); }}
  .filter-checkbox.active {{ border-color: var(--accent); background: rgba(240,180,41,0.1); color: var(--accent); }}

  .filter-checkbox input {{ display: none; }}

  .cond-dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
  }}
  .dot-c1 {{ background: var(--c1); }}
  .dot-c2 {{ background: var(--c2); }}
  .dot-c3 {{ background: var(--c3); }}
  .dot-c4 {{ background: var(--c4); }}

  .filter-select {{
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 6px;
    color: var(--text);
    padding: 7px 12px;
    font-size: 13px;
    font-family: 'Noto Sans TC', sans-serif;
    cursor: pointer;
    outline: none;
    width: 100%;
  }}

  .filter-select:focus {{ border-color: var(--accent); }}

  .filter-actions {{
    display: flex;
    gap: 10px;
    align-items: center;
    margin-top: 16px;
    padding-top: 16px;
    border-top: 1px solid var(--border);
    flex-wrap: wrap;
  }}

  .btn {{
    padding: 9px 20px;
    border-radius: 8px;
    font-size: 13px;
    font-family: 'Noto Sans TC', sans-serif;
    cursor: pointer;
    border: none;
    transition: all 0.2s;
    font-weight: 500;
  }}

  .btn-primary {{
    background: var(--accent);
    color: #000;
  }}
  .btn-primary:hover {{ background: #ffc947; transform: translateY(-1px); }}

  .btn-ghost {{
    background: transparent;
    border: 1px solid var(--border);
    color: var(--muted);
  }}
  .btn-ghost:hover {{ border-color: var(--accent); color: var(--accent); }}

  .result-count {{
    margin-left: auto;
    font-size: 13px;
    color: var(--muted);
  }}

  .result-count span {{
    color: var(--accent);
    font-weight: 700;
    font-family: 'Oswald', sans-serif;
    font-size: 16px;
  }}

  /* 股票格線 */
  .stocks-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
    gap: 16px;
    margin-bottom: 60px;
  }}

  /* 股票卡片 */
  .stock-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    overflow: hidden;
    transition: all 0.25s;
    position: relative;
  }}

  .stock-card::before {{
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2px;
    background: linear-gradient(90deg, var(--accent), var(--accent2));
    opacity: 0;
    transition: opacity 0.25s;
  }}

  .stock-card:hover {{
    border-color: rgba(240,180,41,0.3);
    transform: translateY(-3px);
    box-shadow: 0 12px 40px rgba(0,0,0,0.4), 0 0 0 1px rgba(240,180,41,0.1);
  }}

  .stock-card:hover::before {{ opacity: 1; }}

  .stock-card.hidden {{ display: none; }}

  .card-link {{
    display: block;
    padding: 20px;
    text-decoration: none;
    color: inherit;
  }}

  .card-header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 14px;
  }}

  .stock-code {{
    font-family: 'Oswald', sans-serif;
    font-size: 22px;
    font-weight: 600;
    color: var(--accent);
    letter-spacing: 1px;
  }}

  .stock-name {{
    font-size: 14px;
    color: var(--muted);
    margin-top: 3px;
  }}

  .stock-group {{
    display: inline-block;
    font-size: 10px;
    color: #79c0ff;
    background: rgba(56,139,253,0.12);
    border: 1px solid rgba(56,139,253,0.25);
    border-radius: 4px;
    padding: 1px 7px;
    margin-top: 5px;
    letter-spacing: 0.5px;
  }}

  .price-info {{ text-align: right; }}

  .price {{
    font-family: 'Oswald', sans-serif;
    font-size: 22px;
    font-weight: 600;
  }}

  .change {{
    font-size: 13px;
    font-weight: 500;
    margin-top: 2px;
  }}

  .change.positive {{ color: var(--red); }}  /* 台股漲紅跌綠 */
  .change.negative {{ color: var(--green); }}

  /* 分數進度條 */
  .score-bar {{
    height: 4px;
    background: var(--surface2);
    border-radius: 2px;
    margin-bottom: 12px;
    position: relative;
  }}

  .score-fill {{
    height: 100%;
    background: linear-gradient(90deg, var(--accent), var(--accent2));
    border-radius: 2px;
    transition: width 0.5s ease;
  }}

  .score-label {{
    position: absolute;
    right: 0;
    top: -18px;
    font-size: 10px;
    color: var(--muted);
    letter-spacing: 1px;
  }}

  /* 條件徽章 */
  .badges {{
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
    margin-bottom: 12px;
  }}

  .badge {{
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 500;
    letter-spacing: 0.5px;
    border: 1px solid;
    opacity: 0.3;
    transition: opacity 0.2s;
  }}

  .badge.active {{ opacity: 1; }}

  .badge-c1 {{ color: var(--c1); border-color: var(--c1); background: rgba(240,180,41,0.08); }}
  .badge-c2 {{ color: var(--c2); border-color: var(--c2); background: rgba(124,106,245,0.08); }}
  .badge-c3 {{ color: var(--c3); border-color: var(--c3); background: rgba(34,212,122,0.08); }}
  .badge-c4 {{ color: var(--c4); border-color: var(--c4); background: rgba(56,189,248,0.08); }}

  /* 詳情 */
  .details {{
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 12px;
    min-height: 22px;
  }}

  .detail-item {{
    font-size: 11px;
    color: var(--muted);
    background: var(--surface2);
    padding: 2px 8px;
    border-radius: 4px;
  }}

  /* 查看按鈕 */
  .view-btn {{
    font-size: 12px;
    color: var(--accent);
    letter-spacing: 1px;
    text-align: right;
    opacity: 0;
    transform: translateX(-5px);
    transition: all 0.2s;
  }}

  .stock-card:hover .view-btn {{
    opacity: 1;
    transform: translateX(0);
  }}

  /* 無結果 */
  .no-result {{
    grid-column: 1/-1;
    text-align: center;
    padding: 80px 20px;
    color: var(--muted);
    font-size: 16px;
    background: var(--surface);
    border: 1px dashed var(--border);
    border-radius: 12px;
  }}

  /* Footer */
  footer {{
    border-top: 1px solid var(--border);
    padding: 24px 0;
    text-align: center;
    color: var(--muted);
    font-size: 12px;
    letter-spacing: 1px;
  }}

  /* 捲軸 */
  ::-webkit-scrollbar {{ width: 6px; }}
  ::-webkit-scrollbar-track {{ background: var(--bg); }}
  ::-webkit-scrollbar-thumb {{ background: var(--border); border-radius: 3px; }}

  @media (max-width: 600px) {{
    .header-inner {{ flex-direction: column; align-items: flex-start; }}
    .header-meta {{ text-align: left; }}
    .meta-stats {{ justify-content: flex-start; }}
    .stocks-grid {{ grid-template-columns: 1fr; }}
  }}
</style>
</head>
<body>
<div class="container">
  <header>
    <div class="header-inner">
      <div class="logo-area">
        <div class="logo-title">長線翻倍選股</div>
        <div class="logo-sub">Long-term Doubling Stock Screener</div>
      </div>
      <div class="header-meta">
        <div class="meta-date">{date_str[:4]}.{date_str[4:6]}.{date_str[6:]}</div>
        <div class="meta-stats">
          <div class="stat-item">
            <div class="stat-num" id="shown-count">{total}</div>
            <div class="stat-label">篩出股票</div>
          </div>
          <div class="stat-item">
            <div class="stat-num">{all_passed}</div>
            <div class="stat-label">全條件符合</div>
          </div>
        </div>
      </div>
    </div>
  </header>

  <!-- 篩選面板 -->
  <div class="filter-panel">
    <div class="filter-title">條件篩選</div>
    <div class="filter-grid">
      <div class="filter-group">
        <div class="filter-label">必要條件（可多選）</div>
        <div class="filter-row" style="flex-wrap:wrap; gap:8px;">
          <label class="filter-checkbox" id="cb1">
            <input type="checkbox" onchange="applyFilter()">
            <span class="cond-dot dot-c1"></span>
            漲停整理
          </label>
          <label class="filter-checkbox" id="cb2">
            <input type="checkbox" onchange="applyFilter()">
            <span class="cond-dot dot-c2"></span>
            跳空缺口
          </label>
          <label class="filter-checkbox" id="cb3">
            <input type="checkbox" onchange="applyFilter()">
            <span class="cond-dot dot-c3"></span>
            新高+紅K
          </label>
          <label class="filter-checkbox" id="cb4">
            <input type="checkbox" onchange="applyFilter()">
            <span class="cond-dot dot-c4"></span>
            量能增加
          </label>
        </div>
      </div>
      <div class="filter-group">
        <div class="filter-label">最低通過條件數</div>
        <select class="filter-select" id="min-score" onchange="applyFilter()">
          <option value="1">1 項以上</option>
          <option value="2">2 項以上</option>
          <option value="3" selected>3 項以上</option>
          <option value="4">全部 4 項</option>
        </select>
      </div>
      <div class="filter-group">
        <div class="filter-label">排序方式</div>
        <select class="filter-select" id="sort-by" onchange="applyFilter()">
          <option value="score">條件分數（高→低）</option>
          <option value="change-up">漲幅（高→低）</option>
          <option value="change-down">跌幅（低→高）</option>
          <option value="price-up">股價（高→低）</option>
          <option value="price-down">股價（低→高）</option>
        </select>
      </div>
    </div>
    <div class="filter-actions">
      <button class="btn btn-primary" onclick="applyFilter()">套用篩選</button>
      <button class="btn btn-ghost" onclick="resetFilter()">重置</button>
      <div class="result-count">顯示 <span id="shown-count2">{total}</span> 檔</div>
    </div>
  </div>

  <!-- 股票清單 -->
  <div class="stocks-grid" id="stocks-grid">
    {cards_html}
  </div>
</div>

<footer>
  <div class="container">
    長線翻倍選股系統 · 資料來源：Yahoo Finance · 僅供參考，不構成投資建議
  </div>
</footer>

<script>
  function applyFilter() {{
    const c1 = document.querySelector('#cb1 input').checked;
    const c2 = document.querySelector('#cb2 input').checked;
    const c3 = document.querySelector('#cb3 input').checked;
    const c4 = document.querySelector('#cb4 input').checked;
    const minScore = parseInt(document.getElementById('min-score').value);
    const sortBy = document.getElementById('sort-by').value;
    
    // 更新 checkbox 樣式
    ['cb1','cb2','cb3','cb4'].forEach(id => {{
      const label = document.getElementById(id);
      label.classList.toggle('active', label.querySelector('input').checked);
    }});
    
    const cards = Array.from(document.querySelectorAll('.stock-card'));
    let visible = [];
    
    cards.forEach(card => {{
      const dc1 = card.dataset.c1 === 'true';
      const dc2 = card.dataset.c2 === 'true';
      const dc3 = card.dataset.c3 === 'true';
      const dc4 = card.dataset.c4 === 'true';
      const score = parseInt(card.dataset.score);
      
      let show = score >= minScore;
      if (c1 && !dc1) show = false;
      if (c2 && !dc2) show = false;
      if (c3 && !dc3) show = false;
      if (c4 && !dc4) show = false;
      
      card.classList.toggle('hidden', !show);
      if (show) visible.push(card);
    }});
    
    // 排序
    const grid = document.getElementById('stocks-grid');
    visible.sort((a, b) => {{
      if (sortBy === 'score') return parseInt(b.dataset.score) - parseInt(a.dataset.score);
      if (sortBy === 'change-up') return parseFloat(b.dataset.change||0) - parseFloat(a.dataset.change||0);
      if (sortBy === 'change-down') return parseFloat(a.dataset.change||0) - parseFloat(b.dataset.change||0);
      if (sortBy === 'price-up') return parseFloat(b.dataset.price||0) - parseFloat(a.dataset.price||0);
      if (sortBy === 'price-down') return parseFloat(a.dataset.price||0) - parseFloat(b.dataset.price||0);
      return 0;
    }});
    
    visible.forEach(card => grid.appendChild(card));
    
    const shownCount = visible.length;
    document.getElementById('shown-count').textContent = shownCount;
    document.getElementById('shown-count2').textContent = shownCount;
  }}
  
  function resetFilter() {{
    document.querySelectorAll('.filter-checkbox input').forEach(cb => cb.checked = false);
    document.querySelectorAll('.filter-checkbox').forEach(lb => lb.classList.remove('active'));
    document.getElementById('min-score').value = '3';
    document.getElementById('sort-by').value = 'score';
    applyFilter();
  }}
  
  // 把 data 屬性補完
  document.querySelectorAll('.stock-card').forEach(card => {{
    const priceEl = card.querySelector('.price');
    const changeEl = card.querySelector('.change');
    if (priceEl) card.dataset.price = priceEl.textContent;
    if (changeEl) {{
      const t = changeEl.textContent.replace('%','').replace('+','');
      card.dataset.change = t;
    }}
  }});
</script>
</body>
</html>"""

    # 每日摘要用的名單內嵌在報告內，不另存檔
    summary = json.dumps(
        [{"symbol": str(r.get("symbol", "")), "name": str(r.get("name", ""))} for r in results],
        ensure_ascii=False).replace('</', '<\\/')
    html = html.replace('</body>', f'<script type="application/json" id="result-data">{summary}</script>\n{LIVE_QUOTE_JS}</body>', 1)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(html)
    try:  # 近 60 日走勢小圖（每日排程/走勢小圖.py），失敗不影響報告
        import sys as _spark_sys, os as _spark_os
        _spark_sys.path.append(_spark_os.path.expanduser('~/Desktop/股市/每日排程'))
        import 走勢小圖
        走勢小圖.inject(filepath)
    except Exception as _spark_err:
        print(f'⚠️  走勢小圖略過：{_spark_err}')
    
    print(f"✅ HTML 報告已生成：{filepath}")
    return filepath

if __name__ == "__main__":
    # 測試用假資料
    test_results = [
        {{
            "symbol": "2330", "name": "台積電", "close": 920.0, "change": 2.34,
            "passed_count": 4, "passed": True,
            "conditions": {{"c1_limit_up": True, "c2_gap_up": True, "c3_new_high": True, "c4_volume": True}},
            "details": {{"limit_up_date": "2025-01-15", "gap_date": "2025-01-22", "consecutive_red": 5, "volume_ratio": 1.8}}
        }},
        {{
            "symbol": "2317", "name": "鴻海", "close": 185.5, "change": -0.54,
            "passed_count": 3, "passed": True,
            "conditions": {{"c1_limit_up": True, "c2_gap_up": False, "c3_new_high": True, "c4_volume": True}},
            "details": {{"limit_up_date": "2025-01-10", "consecutive_red": 3, "volume_ratio": 1.45}}
        }},
    ]
    generate_html_report(test_results, {{}})
