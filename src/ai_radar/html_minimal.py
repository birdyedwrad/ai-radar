"""Minimalism theme for the daily briefing page (style: design library「极简主义」).

Reading-first layout: compact header, topic filter, five sections with their own layout,
thumbnails for community work. Colors are black / white / grays only; the only solid black
surface is the active filter chip.
"""

from __future__ import annotations

import html
import re
from typing import TYPE_CHECKING

from ai_radar.renderer import media_key

if TYPE_CHECKING:  # pragma: no cover
    from ai_radar.html_renderer import BriefingDocument, BriefingItem, RawFeedItem

_TOPIC_ORDER = ("工具", "游戏", "动画", "3D", "小项目", "趋势", "其他")
_TOPIC_ALIASES = {
    "工具": "工具", "技能": "工具", "skill": "工具", "插件": "工具", "效率": "工具", "编程": "工具",
    "游戏": "游戏", "game": "游戏",
    "动画": "动画", "视频": "动画", "影视": "动画", "短片": "动画",
    "3d": "3D", "建模": "3D",
    "小项目": "小项目", "项目": "小项目", "demo": "小项目",
    "趋势": "趋势", "播客": "趋势", "观点": "趋势", "争议": "趋势", "研究": "趋势", "行业": "趋势",
}
_SECTION_TITLES_SHORT = {
    "tips": "工具技巧",
    "picks": "官方点名",
    "circle": "我的圈子",
    "actions": "我能怎么用",
    "brief": "速览",
}
_SECTION_DEFAULT_TOPIC = {"tips": "工具"}
_SECTION_PURPOSE = {
    "tips": "新用法、隐藏功能、额度和版本里的实质变化",
    "picks": "官方号转发、引用、回复、精选过的社区项目",
    "circle": "你关注的博主、频道、仓库今天在做什么",
    "actions": "基于今天的内容，你可以动手做的事",
    "brief": "一行一条，扫一眼就行",
}
_LEAD_LABELS = ("做了什么", "是什么", "要点", "第一步")
_QUOTE_LABELS = ("官方怎么说",)
_CODE_RE = re.compile(r"`([^`]+)`")

CSS = """
:root{
  --paper:#FFFFFF; --ink:#111111; --note:#686868; --line:#E5E5E5; --panel:#F1F1F1;
  --col:720px; --gut:24px; --s1:8px; --s2:16px; --s3:32px; --s4:64px; --s5:128px;
  --fs-display:96px; --fs-h2:40px; --fs-h3:22px; --fs-body:16px; --fs-note:13px;
  --ease:cubic-bezier(0.25,0.1,0.25,1);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:72px}
body{margin:0;background:var(--paper);color:var(--ink);
  font-family:"Helvetica Neue","PingFang SC","Noto Sans SC",sans-serif;
  font-size:var(--fs-body);line-height:1.75;-webkit-font-smoothing:antialiased;
  font-variant-numeric:tabular-nums}
a{color:inherit;text-decoration:none}
a:focus-visible,button:focus-visible,input:focus-visible{outline:2px solid var(--ink);outline-offset:3px}
code{font-family:"SF Mono",Menlo,monospace;font-size:.9em;background:var(--panel);padding:1px 5px}
.wrap{max-width:calc(var(--col) + 2*var(--gut));margin:0 auto;padding:0 var(--gut)}
.topbar{position:sticky;top:0;z-index:5;background:rgba(255,255,255,.96);border-bottom:1px solid var(--line)}
.topbar .wrap{display:flex;gap:var(--s2);align-items:center;min-height:56px;overflow-x:auto;scrollbar-width:none}
.topbar .wrap::-webkit-scrollbar{display:none}
.brand{font-weight:500;letter-spacing:.12em;font-size:var(--fs-note);white-space:nowrap}
.topbar nav{display:flex;gap:var(--s2);margin-left:auto}
.topbar nav a{font-size:var(--fs-note);color:var(--note);white-space:nowrap;padding:4px 0;border-bottom:1px solid transparent}
.topbar nav a:hover{color:var(--ink);border-bottom-color:var(--ink)}
.head{padding:48px 0 var(--s3)}
.kicker{font-size:var(--fs-note);letter-spacing:.12em;color:var(--note);margin:0}
.date{font-size:var(--fs-display);font-weight:200;line-height:1;letter-spacing:.02em;margin:var(--s2) 0 var(--s3)}
.date small{font-size:var(--fs-note);font-weight:400;letter-spacing:.12em;color:var(--note);margin-left:var(--s2)}
.overview{font-size:var(--fs-h3);font-weight:300;line-height:1.6;margin:0 0 var(--s3);max-width:36em}
.stats{display:flex;flex-wrap:wrap;gap:var(--s1) var(--s3);font-size:var(--fs-note);color:var(--note);margin:0;padding:0;list-style:none}
.stats b{color:var(--ink);font-weight:500}
.filters{display:flex;flex-wrap:wrap;gap:var(--s1);padding:var(--s2) 0 0;margin-top:var(--s2)}
.filters .lab{font-size:var(--fs-note);color:var(--note);margin-right:var(--s1);align-self:center}
.chip{font:inherit;font-size:var(--fs-note);color:var(--ink);background:transparent;border:1px solid var(--line);
  padding:4px 12px;cursor:pointer;transition:background .4s var(--ease),border-color .4s var(--ease)}
.chip:hover{border-color:var(--ink)}
.chip:active{background:var(--panel)}
.chip[aria-pressed="true"]{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.chip:disabled{color:#9A9A9A;border-color:var(--line);cursor:not-allowed;background:transparent}
.chip .n{margin-left:4px;font-weight:300}
.toc{list-style:none;margin:var(--s3) 0 0;padding:0;border-top:1px solid var(--ink)}
.toc li{border-bottom:1px solid var(--line)}
.toc a{display:grid;grid-template-columns:40px 1fr auto;gap:var(--s2);align-items:baseline;padding:12px 0}
.toc a:hover .t{border-bottom:1px solid var(--ink)}
.toc .no{font-size:var(--fs-note);color:var(--note);letter-spacing:.12em}
.toc .t{font-size:var(--fs-body)}
.toc .d{display:block;font-size:var(--fs-note);color:var(--note);line-height:1.6}
.toc .c{font-size:var(--fs-note);color:var(--note);white-space:nowrap}
.toc .c b{color:var(--ink);font-weight:500}
section.sec{padding:var(--s3) 0 var(--s3);margin-top:var(--s4);border-top:2px solid var(--ink)}
.sec-head{display:flex;align-items:baseline;gap:var(--s2);margin-bottom:var(--s1)}
.sec-no{font-size:var(--fs-note);letter-spacing:.12em;color:var(--note)}
.sec-count{margin-left:auto;font-size:var(--fs-note);color:var(--note);white-space:nowrap}
.idx{color:var(--ink);font-weight:500;margin-right:2px}
.sec h2{font-size:var(--fs-h2);font-weight:200;letter-spacing:.02em;line-height:1.2;margin:0}
.sec-note{font-size:var(--fs-note);color:var(--note);margin:0 0 var(--s3)}
.items{list-style:none;margin:0;padding:0}
.item{padding:var(--s3) 0;border-top:1px solid var(--line)}
.item:first-child{border-top:0;padding-top:var(--s2)}
.item.is-hidden{display:none}
.tagline{font-size:var(--fs-note);letter-spacing:.06em;color:var(--note);margin:0 0 6px}
.tagline .topic{color:var(--ink)}
.item h3{font-size:var(--fs-h3);font-weight:400;line-height:1.45;margin:0 0 var(--s1)}
.lead{margin:0 0 var(--s1)}
.quote{margin:0 0 var(--s1);padding-left:var(--s2);border-left:1px solid var(--ink);color:var(--ink)}
.aside{margin:0 0 4px;font-size:var(--fs-note);color:var(--note);line-height:1.7}
.aside b{font-weight:500;color:var(--ink)}
.links{display:flex;flex-wrap:wrap;gap:var(--s2);margin-top:var(--s1);font-size:var(--fs-note)}
.links a{border-bottom:1px solid var(--ink);padding-bottom:1px}
.links a:hover{color:var(--note);border-bottom-color:var(--note)}
.with-thumb{display:grid;grid-template-columns:200px 1fr;gap:var(--s3);align-items:start}
.thumb{display:block;aspect-ratio:16/10;background:var(--panel);overflow:hidden}
.thumb img{width:100%;height:100%;object-fit:cover;display:block}
.sec-actions .item h3{font-size:var(--fs-h3)}
.sec-actions .step{margin:var(--s1) 0 0;padding:var(--s2);background:var(--panel)}
.sec-actions .step b{font-weight:500}
.sec-brief .item{padding:12px 0}
.sec-brief .item h3{font-size:var(--fs-body);font-weight:400;margin:0}
.sec-brief .item h3{display:block}
.sec-brief .item .links{margin:2px 0 0}
.empty{color:var(--note);font-size:var(--fs-note)}
.raw-tools{display:flex;flex-wrap:wrap;gap:var(--s1);margin-bottom:var(--s2)}
.raw-q{width:100%;font:inherit;font-size:var(--fs-note);padding:8px 12px;border:1px solid var(--line);margin-bottom:var(--s2)}
.raw-row{padding:12px 0;border-top:1px solid var(--line);font-size:var(--fs-note);line-height:1.6}
.raw-row a{font-size:15px}
.raw-row .m{color:var(--note);display:block}
.raw-row.is-hidden,.raw-row.is-collapsed{display:none}
.more{font:inherit;font-size:var(--fs-note);background:none;border:1px solid var(--ink);padding:8px 16px;cursor:pointer;margin-top:var(--s2)}
.more:hover{background:var(--panel)}
footer{padding:var(--s4) 0;border-top:1px solid var(--line);font-size:var(--fs-note);color:var(--note)}
footer a{border-bottom:1px solid var(--note)}
@media (max-width:640px){
  :root{--fs-display:56px;--fs-h2:28px;--fs-h3:19px;--gut:16px}
  .head{padding:var(--s3) 0 var(--s2)}
  .with-thumb{grid-template-columns:96px 1fr;gap:var(--s2)}
  .overview{font-size:18px}
  .sec-head{flex-wrap:wrap;row-gap:4px}
  .sec-no{width:100%}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}
@media print{.topbar,.filters,.raw-tools,.raw-q,.more{display:none}}
"""

SCRIPT = """
(function(){
  var chips=document.querySelectorAll('.filters .chip');
  var items=document.querySelectorAll('.item[data-topic]');
  chips.forEach(function(c){c.addEventListener('click',function(){
    var t=c.getAttribute('data-topic');
    chips.forEach(function(x){x.setAttribute('aria-pressed', x===c?'true':'false');});
    items.forEach(function(it){it.classList.toggle('is-hidden', t!=='all' && it.getAttribute('data-topic')!==t);});
  });});
  var rc=document.querySelectorAll('.raw-tools .chip'), rq=document.getElementById('raw-q'),
      rows=document.querySelectorAll('.raw-row'), more=document.getElementById('raw-more'),
      cat='all', open=false, limit=20;
  function upd(){
    var q=rq?rq.value.trim().toLowerCase():'', f=cat!=='all'||q!=='', n=0;
    rows.forEach(function(r){
      var ok=(cat==='all'||r.getAttribute('data-cat')===cat)&&(!q||r.getAttribute('data-s').indexOf(q)>-1);
      r.classList.toggle('is-hidden',!ok);
      if(ok){n++; r.classList.toggle('is-collapsed', !f&&!open&&n>limit);} else r.classList.remove('is-collapsed');
    });
    if(more){more.style.display=(f||n<=limit)?'none':''; more.textContent=open?'收起':'展开全部 '+n+' 条';}
  }
  rc.forEach(function(c){c.addEventListener('click',function(){cat=c.getAttribute('data-cat');
    rc.forEach(function(x){x.setAttribute('aria-pressed', x===c?'true':'false');}); upd();});});
  if(rq) rq.addEventListener('input',upd);
  if(more) more.addEventListener('click',function(){open=!open;upd();});
  upd();
})();
"""


def _esc(text: str) -> str:
    return html.escape(text or "")


def _inline(text: str) -> str:
    """Escape text and render `code` spans."""
    out: list[str] = []
    last = 0
    for m in _CODE_RE.finditer(text or ""):
        out.append(_esc(text[last : m.start()]))
        out.append(f"<code>{_esc(m.group(1))}</code>")
        last = m.end()
    out.append(_esc((text or "")[last:]))
    return "".join(out)


def _topic_of(part: str) -> str:
    key = part.lower().strip("【】[] ")
    for alias, canon in _TOPIC_ALIASES.items():
        if alias in key:
            return canon
    return ""


def split_tag(tag: str) -> tuple[str, str]:
    """'[B站 · 扎克鸡 · 游戏]' -> ('B站 · 扎克鸡', '游戏'). The topic may sit in any part."""
    parts = [p.strip() for p in re.split(r"[·•|｜]", (tag or "").strip("[] ")) if p.strip()]
    topic = ""
    source_parts: list[str] = []
    for i, part in enumerate(parts):
        t = _topic_of(part) if i > 0 else ""
        if t and not topic:
            topic = t
        elif t and t == topic and part.strip("【】[] ") == t:
            continue  # same topic word repeated
        else:
            source_parts.append(part)
    return " · ".join(source_parts), topic


def _thumb_for(item: BriefingItem, media: dict[str, str]) -> str:
    for lk in item.links:
        thumb = media.get(media_key(lk.url))
        if thumb:
            return thumb
    return ""


def _render_item(item: BriefingItem, sec_key: str, media: dict[str, str], index: int = 0) -> str:
    source, topic = split_tag(item.tag)
    topic = topic or _SECTION_DEFAULT_TOPIC.get(sec_key, "")
    topic_attr = topic or "其他"
    tag_bits: list[str] = []
    if index and sec_key != "brief":
        tag_bits.append(f'<span class="idx">{index:02d}</span>')
    if topic:
        tag_bits.append(f'<span class="topic">{_esc(topic)}</span>')
    if source:
        tag_bits.append(_esc(source))
    if item.meta:
        tag_bits.append(_esc(item.meta))
    tagline = f'<p class="tagline">{" · ".join(tag_bits)}</p>' if tag_bits else ""

    links = "".join(
        f'<a href="{_esc(lk.url)}" target="_blank" rel="noopener noreferrer">{_esc(lk.label or "原文")} ↗</a>'
        for lk in item.links
    )
    links_html = f'<div class="links">{links}</div>' if links else ""

    if sec_key == "brief":
        return (
            f'<li class="item" data-topic="{_esc(topic_attr)}">{tagline}'
            f"<h3>{_inline(item.title)}</h3>{links_html}</li>"
        )

    body: list[str] = []
    lead_done = False
    for pt in item.points:
        full_label = pt.label or ""
        label = full_label.split(" ")[0]
        if sec_key == "actions" and label == "第一步":
            body.append(f'<p class="step"><b>第一步</b>　{_inline(pt.text)}</p>')
        elif label in _QUOTE_LABELS:
            body.append(f'<p class="quote">{_inline(pt.text)}</p>')
        elif not lead_done and (label in _LEAD_LABELS or not full_label):
            body.append(f'<p class="lead">{_inline(pt.text)}</p>')
            lead_done = True
        else:
            lab = f"<b>{_esc(full_label)}</b>　" if full_label else ""
            body.append(f'<p class="aside">{lab}{_inline(pt.text)}</p>')

    text_html = f"{tagline}<h3>{_inline(item.title)}</h3>{''.join(body)}{links_html}"
    thumb = _thumb_for(item, media) if sec_key in ("picks", "circle", "tips") else ""
    if thumb:
        first_url = _esc(item.links[0].url) if item.links else "#"
        return (
            f'<li class="item with-thumb" data-topic="{_esc(topic_attr)}">'
            f'<a class="thumb" href="{first_url}" target="_blank" rel="noopener noreferrer" tabindex="-1" aria-hidden="true">'
            f'<img src="{_esc(thumb)}" alt="" loading="lazy" referrerpolicy="no-referrer"></a>'
            f"<div>{text_html}</div></li>"
        )
    return f'<li class="item" data-topic="{_esc(topic_attr)}">{text_html}</li>'


def _render_raw(raw_items: list[RawFeedItem], title: str = "今天抓到的全部内容") -> str:
    if not raw_items:
        return ""
    counts: dict[str, tuple[str, int]] = {}
    for it in raw_items:
        label, n = counts.get(it.category, (it.category_label, 0))
        counts[it.category] = (label, n + 1)
    chips = [f'<button class="chip" type="button" data-cat="all" aria-pressed="true">全部<span class="n">{len(raw_items)}</span></button>']
    chips += [
        f'<button class="chip" type="button" data-cat="{_esc(cat)}" aria-pressed="false">{_esc(label)}<span class="n">{n}</span></button>'
        for cat, (label, n) in counts.items()
    ]
    rows = []
    for it in raw_items:
        blob = f"{it.category_label} {it.group} {it.title} {it.summary}".lower()
        meta = " · ".join(x for x in (it.category_label, it.group if it.group != it.category_label else "", it.meta) if x)
        summ = f'<span class="m">{_esc(it.summary[:160])}</span>' if it.summary else ""
        rows.append(
            f'<li class="raw-row" data-cat="{_esc(it.category)}" data-s="{_esc(blob)}">'
            f'<span class="m">{_esc(meta)}</span>'
            f'<a href="{_esc(it.url)}" target="_blank" rel="noopener noreferrer">{_esc(it.title)}</a>{summ}</li>'
        )
    return f"""
<section class="sec" id="sec-raw" aria-labelledby="h-raw">
  <div class="sec-head"><span class="sec-no">全量</span><h2 id="h-raw">{_esc(title)}</h2></div>
  <p class="sec-note">早报从这 {len(raw_items)} 条里挑出来。按渠道筛选，或搜 @博主、仓库名、关键词。</p>
  <div class="raw-tools">{''.join(chips)}</div>
  <input id="raw-q" class="raw-q" type="search" placeholder="搜索全部 {len(raw_items)} 条…" aria-label="搜索全部内容">
  <ol class="items">{''.join(rows)}</ol>
  <button id="raw-more" class="more" type="button">展开全部</button>
</section>"""


def render_minimal_page(
    doc: BriefingDocument,
    *,
    media: dict[str, str] | None = None,
    raw_items: list[RawFeedItem] | None = None,
    prev_date: str | None = None,
    archive_href: str = "index.html",
    research_href: str | None = None,
    raw_href: str | None = None,
    page_title_prefix: str = "AI Radar 每日情报",
    brand_label: str = "AI RADAR",
    raw_title: str | None = None,
    backfill_href: str | None = None,
) -> str:
    media = media or {}
    raw_list = raw_items or []

    nav = [
        f'<a href="#sec-{_esc(sec.key)}">{_esc(_SECTION_TITLES_SHORT.get(sec.key, sec.title[:6]))}</a>'
        for sec in doc.sections
    ]
    if raw_list:
        nav.append('<a href="#sec-raw">全量</a>')
    nav.append(f'<a href="{_esc(archive_href)}">往期</a>')
    if research_href:
        nav.append(f'<a href="{_esc(research_href)}">30 天调研</a>')
    if backfill_href:
        nav.append(f'<a href="{_esc(backfill_href)}">{_esc(backfill_href.split("/")[-2][5:].lstrip("0"))} 月回溯</a>')
    nav.append('<a href="https://aihot.news/" target="_blank" rel="noopener noreferrer">aihot ↗</a>')

    # Topic filter chips (only topics that occur today)
    topic_counts: dict[str, int] = {}
    for sec in doc.sections:
        for it in sec.items:
            t = split_tag(it.tag)[1] or _SECTION_DEFAULT_TOPIC.get(sec.key, "其他")
            topic_counts[t] = topic_counts.get(t, 0) + 1
    chips = ['<button class="chip" type="button" data-topic="all" aria-pressed="true">全部</button>']
    for t in _TOPIC_ORDER:
        if t in topic_counts:
            chips.append(
                f'<button class="chip" type="button" data-topic="{_esc(t)}" aria-pressed="false">'
                f'{_esc(t)}<span class="n">{topic_counts[t]}</span></button>'
            )

    sections: list[str] = []
    for idx, sec in enumerate(doc.sections, start=1):
        if sec.items:
            body = "".join(_render_item(it, sec.key, media, i) for i, it in enumerate(sec.items, start=1))
            body_html = f'<ol class="items">{body}</ol>'
        else:
            body_html = f'<p class="empty">{_esc(sec.empty_note)}</p>'
        note = f'<p class="sec-note">{_esc(sec.note)}</p>' if sec.note else ""
        sections.append(
            f'<section class="sec sec-{_esc(sec.key)}" id="sec-{_esc(sec.key)}" aria-labelledby="h-{_esc(sec.key)}">'
            f'<div class="sec-head"><span class="sec-no">{idx:02d} / {len(doc.sections):02d}</span>'
            f'<h2 id="h-{_esc(sec.key)}">{_esc(sec.title)}</h2>'
            f'<span class="sec-count">{len(sec.items)} 条</span></div>{note}{body_html}</section>'
        )

    toc_rows = "".join(
        f'<li><a href="#sec-{_esc(sec.key)}"><span class="no">{i:02d}</span>'
        f'<span><span class="t">{_esc(sec.title)}</span>'
        f'<span class="d">{_esc(_SECTION_PURPOSE.get(sec.key, ""))}</span></span>'
        f'<span class="c"><b>{len(sec.items)}</b> 条</span></a></li>'
        for i, sec in enumerate(doc.sections, start=1)
    )
    toc_html = f'<ol class="toc" aria-label="今日目录">{toc_rows}</ol>' if doc.sections else ""
    month_day = doc.date[5:].replace("-", ".") if len(doc.date) >= 10 else doc.date
    check = f"<li>核验 <b>{_esc(doc.check_note)}</b></li>" if doc.check_note else ""
    prev = (
        f'<a href="{_esc(prev_date)}-briefing.html">上一期 {_esc(prev_date)}</a> · ' if prev_date else ""
    )
    raw_link = raw_href or f"{doc.date}-raw.md"

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(page_title_prefix)} · {_esc(doc.date)}</title>
<style>{CSS}</style>
</head>
<body>
<header class="topbar"><div class="wrap"><span class="brand">{_esc(brand_label)}</span><nav aria-label="板块导航">{''.join(nav)}</nav></div></header>
<main class="wrap">
  <div class="head">
    <p class="kicker">每日情报 · {_esc(doc.date[:4])} · {_esc(doc.window_text.split("（")[0])}</p>
    <p class="date">{_esc(month_day)}<small>约 {doc.reading_minutes} 分钟读完</small></p>
    <p class="overview">{_inline(doc.overview)}</p>
    {toc_html}
    <ul class="stats" style="margin-top:var(--s2)"><li>精选 <b>{doc.curated_count}</b> 条</li><li>原始 <b>{len(raw_list) or doc.raw_item_count}</b> 条</li>{check}</ul>
    <div class="filters" role="group" aria-label="按主题筛选"><span class="lab">主题</span>{''.join(chips)}</div>
  </div>
  {''.join(sections)}
  {_render_raw(raw_list, raw_title or "今天抓到的全部内容")}
</main>
<footer><div class="wrap">{prev}<a href="{_esc(raw_link)}">本期原始素材</a> · 生成于 {_esc(doc.generated_at or doc.date)} · 风格：极简主义</div></footer>
<script>{SCRIPT}</script>
</body>
</html>
"""


def render_minimal_archive(
    entries: list[dict],
    *,
    latest_href: str = "latest-briefing.html",
    research_href: str | None = None,
) -> str:
    latest_date = entries[0]["date"] if entries else ""
    nav = [f'<a href="{_esc(latest_href)}">最新一期</a>']
    if research_href:
        nav.append(f'<a href="{_esc(research_href)}">30 天调研</a>')
    nav.append('<a href="https://aihot.news/" target="_blank" rel="noopener noreferrer">aihot ↗</a>')
    rows = []
    for e in entries:
        d = _esc(str(e["date"]))
        ov = _esc(str(e.get("overview", "")))
        raw = f' · <a href="{d}-raw.md">原始素材</a>' if e.get("has_raw") else ""
        rows.append(
            f'<li class="item" data-s="{d} {ov.lower()}"><p class="tagline"><span class="idx">{d}</span>'
            f' · {int(e.get("curated_count", 0) or 0)} 条精选{raw}</p>'
            f'<h3><a href="{d}-briefing.html">{ov or d}</a></h3></li>'
        )
    body = f'<ol class="items">{"".join(rows)}</ol>' if rows else '<p class="empty">还没有生成过早报。</p>'
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI Radar 往期归档</title>
<style>{CSS}
.item.is-hidden{{display:none}} .item h3 a:hover{{border-bottom:1px solid var(--ink)}}</style>
</head>
<body>
<header class="topbar"><div class="wrap"><span class="brand">AI RADAR</span><nav aria-label="归档导航">{''.join(nav)}</nav></div></header>
<main class="wrap">
  <div class="head">
    <p class="kicker">往期归档 · 共 {len(entries)} 期</p>
    <p class="date">归档<small>{('最新 ' + _esc(latest_date)) if latest_date else ''}</small></p>
    <input id="q" class="raw-q" type="search" placeholder="按日期（如 2026-11）或关键词搜索" aria-label="搜索往期">
  </div>
  <section class="sec" aria-label="全部期数">{body}</section>
</main>
<footer><div class="wrap">风格：极简主义</div></footer>
<script>
(function(){{var q=document.getElementById('q'),rows=document.querySelectorAll('.item[data-s]');
if(q)q.addEventListener('input',function(){{var v=q.value.trim().toLowerCase();
rows.forEach(function(r){{r.classList.toggle('is-hidden',v!==''&&r.getAttribute('data-s').indexOf(v)===-1);}});}});}})();
</script>
</body>
</html>
"""
