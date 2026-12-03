"""Use-case-first daily page (structured RadarDoc).

Reader flow: pick what you want to make (tabs) → narrow by model / agent / source platform →
read key points → work wall grouped by category (with tech routes) → tips → agent cards → actions.

Style: design library「极简主义」(black / white / grays, thin display type, hairlines).
Content-over-style exceptions (user request): tags are colour-coded by type — use = clay,
model = blue, agent = green, platform = gray — thumbnails keep their colours, and the work
wall uses a 2-column grid.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import html
import re
from typing import Any

from ai_radar.html_minimal import CSS as BASE_CSS, _inline, _render_raw
from ai_radar.radar_schema import WORK_CATEGORIES, RadarDoc, RadarEntry, reading_minutes
from ai_radar.renderer import media_key

_AIHOT_LINKS = (
    ("新闻精选", "https://aihot.news/"),
    ("额度重置监控", "https://aihot.news/resets"),
    ("Token 羊毛", "https://aihot.news/free-tokens"),
    ("模型榜", "https://aihot.news/leaderboard"),
)
_PLATFORM_ORDER = ("X", "YouTube", "GitHub", "HN", "B站", "Hugging Face", "Product Hunt", "TapTap", "网站")
_CATEGORY_LABEL = {"游戏": "AI 游戏", "动画视频": "AI 动画 / 视频", "3D": "3D / 建模", "工具应用": "工具 / 应用", "其他": "其他"}

CSS = BASE_CSS + """
:root{--col:980px;
  --use-bg:#FBEDE3;--use-ink:#8A3B12;--model-bg:#E6F0FB;--model-ink:#0C447C;
  --agent-bg:#E7F3E1;--agent-ink:#2F5A0F;--plat-bg:#EFEFEF;--plat-ink:#3A3A3A}
.narrow{max-width:720px}
.tabs{display:flex;flex-wrap:wrap;gap:var(--s1) var(--s3);margin:var(--s3) 0 0;padding:0;border-bottom:1px solid var(--line)}
.tabs .lab,.facets .lab{font-size:var(--fs-note);color:var(--note);align-self:center;min-width:44px}
.tab{font:inherit;font-size:var(--fs-body);background:none;border:0;border-bottom:2px solid transparent;
  padding:8px 0;margin-bottom:-1px;color:var(--note);cursor:pointer;transition:color .4s var(--ease),border-color .4s var(--ease)}
.tab:hover{color:var(--ink)}
.tab[aria-selected="true"]{color:var(--use-ink);border-bottom-color:var(--use-ink)}
.tab .n{font-size:var(--fs-note);margin-left:4px;color:var(--note)}
.facets{display:flex;flex-wrap:wrap;gap:var(--s1);margin-top:12px;align-items:center}
.chip[data-k="model"][aria-pressed="true"]{background:var(--model-ink);border-color:var(--model-ink);color:#fff}
.chip[data-k="agent"][aria-pressed="true"]{background:var(--agent-ink);border-color:var(--agent-ink);color:#fff}
.chip[data-k="plat"][aria-pressed="true"]{background:var(--plat-ink);border-color:var(--plat-ink);color:#fff}
.chip[data-k="model"]{border-color:#BBD3EE}.chip[data-k="agent"]{border-color:#C6DFB7}
.tg{display:inline-block;font-size:12px;line-height:1.6;padding:0 7px;margin:0 6px 4px 0;border-radius:2px;letter-spacing:.02em;white-space:nowrap}
.tg-use{background:var(--use-bg);color:var(--use-ink)}
.tg-model{background:var(--model-bg);color:var(--model-ink)}
.tg-agent{background:var(--agent-bg);color:var(--agent-ink)}
.tg-plat{background:var(--plat-bg);color:var(--plat-ink)}
.tags{margin:var(--s1) 0 0}
.legend{font-size:12px;color:var(--note);margin:12px 0 0}
.rows{list-style:none;margin:0;padding:0}
.row{padding:14px 0;border-top:1px solid var(--line)}
.row:first-child{border-top:0}
.row .tagline{margin-bottom:2px}
.row-title{margin:0 0 4px;font-size:17px;line-height:1.5}
.row-title a:hover{border-bottom:1px solid var(--ink)}
.rel{margin:0 0 6px;font-size:14px;color:var(--note)}
.rel::before{content:"↳ ";color:var(--use-ink)}
details.fold{margin:4px 0}
details.fold summary{cursor:pointer;font-size:12px;color:var(--note);list-style:none}
details.fold summary::-webkit-details-marker{display:none}
details.fold summary::before{content:"+ "}
details.fold[open] summary::before{content:"− "}
.devzone{margin-top:var(--s3);border:1px solid var(--line);padding:12px 16px;max-width:720px}
.devzone summary{cursor:pointer;font-size:14px;list-style:none}
.devzone summary::-webkit-details-marker{display:none}
.devzone summary::before{content:"▸ ";color:var(--note)}
.devzone[open] summary::before{content:"▾ "}
.devzone .hint{color:var(--note);font-size:12px;margin-left:var(--s1)}
abbr.gl{text-decoration:none;border-bottom:1px dashed var(--note);cursor:help}
.lv{font-size:12px;padding:0 6px;border:1px solid var(--line);border-radius:2px}
.lv-入门{color:#2F5A0F;border-color:#C6DFB7}
.lv-进阶{color:#0C447C;border-color:#BBD3EE}
.lv-开发者{color:#686868}
.fpanel{margin-top:var(--s2);border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:10px 0}
.fpanel summary{cursor:pointer;font-size:var(--fs-note);list-style:none}
.fpanel summary::-webkit-details-marker{display:none}
.fpanel summary::before{content:"+ ";color:var(--note)}
.fpanel[open] summary::before{content:"− "}
.fpanel .hint{color:var(--note);margin-left:var(--s1)}
.fpanel[open]{padding-bottom:var(--s2)}
.pager{display:flex;justify-content:space-between;font-size:var(--fs-note);margin-bottom:var(--s2)}
.pager a{border-bottom:1px solid var(--ink)}
.pager .off{color:#B5B5B5}
.stats a{border-bottom:1px solid var(--line)}
.stats a:hover{border-bottom-color:var(--ink)}
.sorter{display:flex;gap:var(--s1);align-items:center;margin-top:12px}
.sorter .lab{font-size:var(--fs-note);color:var(--note);min-width:44px}
.when{color:var(--note);font-variant-numeric:tabular-nums}
.legend .tg{margin-right:4px}
.top3{list-style:none;margin:var(--s2) 0 0;padding:0;border-top:1px solid var(--ink)}
.top3 li{display:grid;grid-template-columns:32px 1fr;gap:var(--s2);padding:12px 0;border-bottom:1px solid var(--line)}
.top3 .no{font-size:var(--fs-note);color:var(--note);padding-top:3px}
.top3 a{font-size:17px}
.top3 a:hover{border-bottom:1px solid var(--ink)}
.top3 .why{display:block;font-size:var(--fs-note);color:var(--note)}
.keypoints{background:var(--panel);padding:var(--s2) var(--s2) var(--s2) 36px;margin:0 0 var(--s3);max-width:720px}
.keypoints li{margin:2px 0}
.keypoints .h{list-style:none;margin-left:-20px;font-size:var(--fs-note);letter-spacing:.12em;color:var(--note)}
.catgroup{margin-bottom:var(--s3)}
.cat{font-size:var(--fs-note);letter-spacing:.12em;color:var(--note);margin:0 0 var(--s2);font-weight:400}
.cat b{color:var(--ink);font-weight:500;letter-spacing:.04em;font-size:15px;margin-right:6px}
.wall{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--s3) var(--s2);list-style:none;margin:0;padding:0}
.work h3{font-size:17px!important;line-height:1.45}
.work .lead{font-size:15px;line-height:1.65}
.work{display:flex;flex-direction:column;border-top:1px solid var(--line);padding-top:var(--s2)}
.work .thumb{margin-bottom:var(--s2);aspect-ratio:16/9}
.work h3{font-size:17px}
.route{margin:var(--s1) 0 0;font-size:14px;line-height:1.7}
.route .lbl{font-size:12px;color:var(--note);margin-right:6px}
.route .step{display:inline-block;border:1px solid var(--line);padding:0 6px;margin:2px 0}
.route .arr{color:var(--note);margin:0 4px}
.routes{list-style:none;margin:0;padding:0;max-width:720px}
.routes li{padding:10px 0;border-top:1px solid var(--line)}
.agents{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--s2);list-style:none;margin:0;padding:0}
.agent{border:1px solid var(--line);padding:var(--s2)}
.copy{float:right;margin:0 0 0 var(--s1);padding:0 2px;border:0;background:none;font:inherit;font-size:var(--fs-note);
  letter-spacing:0;color:var(--note);cursor:pointer;border-bottom:1px dotted var(--note)}
.copy:hover{color:var(--ink);border-bottom-color:var(--ink)}.copy.ok{color:var(--agent-ink);border-bottom-color:transparent}
.agent h3{font-size:var(--fs-body);font-weight:500;margin:0 0 4px}
.agent p{margin:0 0 6px;font-size:14px;line-height:1.65}
.agent .tip{color:var(--note)}
.none{display:none;color:var(--note);font-size:var(--fs-note);padding:var(--s2) 0}
.sec.is-empty .none{display:block}
.sec.is-empty .keypoints{display:none}
.is-off{display:none!important}
.out{display:flex;flex-wrap:wrap;gap:var(--s1) var(--s3)}
.out a{border-bottom:1px solid var(--note)}
/* day menu: fixed sidebar on wide screens, drawer behind the 目录 button elsewhere */
#menu-t{display:none}
.side{position:fixed;top:0;left:0;bottom:0;width:208px;overflow-y:auto;background:var(--paper);
  border-right:1px solid var(--line);padding:16px 16px 48px;z-index:6;font-size:14px}
.side .home{display:block;font-weight:500;letter-spacing:.12em;font-size:var(--fs-note);margin:4px 0 16px}
.side details{margin:0 0 8px}
.side summary{cursor:pointer;font-size:var(--fs-note);letter-spacing:.08em;color:var(--note);padding:4px 0;list-style:none}
.side summary::-webkit-details-marker{display:none}
.side summary::before{content:"▸ ";font-size:10px}
.side details[open] summary::before{content:"▾ "}
.side ul{list-style:none;margin:0 0 4px;padding:0}
.side li a{display:flex;justify-content:space-between;padding:3px 8px;border-left:2px solid transparent;color:var(--ink)}
.side li a:hover{background:var(--panel)}
.side li a.on{border-left-color:var(--use-ink);background:var(--use-bg);color:var(--use-ink)}
.side li a .n{color:var(--note);font-size:12px}
.side li a.month{font-weight:500}
.side .group{margin-top:16px;padding-top:12px;border-top:1px solid var(--line)}
.menu-close{display:none;float:right;font-size:var(--fs-note);cursor:pointer;color:var(--note)}
.menu-btn{display:none;font-size:var(--fs-note);border:1px solid var(--ink);padding:2px 10px;cursor:pointer;white-space:nowrap}
body.has-menu{padding-left:208px}
@media (max-width:1180px){
  body.has-menu{padding-left:0}
  .side{display:none}
  .menu-btn,.menu-close{display:inline-block}
  #menu-t:checked ~ .side{display:block;width:min(280px,86vw);box-shadow:0 0 0 100vmax rgba(0,0,0,.25)}
}
@media (max-width:1000px){.wall{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:860px){.agents{grid-template-columns:1fr 1fr}}
@media (max-width:640px){.wall{grid-template-columns:1fr}}
@media (max-width:640px){.agents{grid-template-columns:1fr}
  .tabs{flex-wrap:nowrap;overflow-x:auto;gap:0 var(--s2);scrollbar-width:none}.tabs::-webkit-scrollbar{display:none}
  .tab{font-size:15px;white-space:nowrap}.tabs .lab{white-space:nowrap}}
"""

SCRIPT = """
(function(){
  var st={use:'all',model:'all',agent:'all',plat:'all'};
  var tabs=document.querySelectorAll('.tab[data-use]');
  var chips=document.querySelectorAll('.facets .chip');
  var items=document.querySelectorAll('[data-f]');
  var groups=document.querySelectorAll('.catgroup');
  var secs=document.querySelectorAll('section.sec[data-filterable]');
  var top=document.getElementById('top3');
  function has(el,k,v){return v==='all'||('|'+(el.getAttribute('data-'+k)||'')+'|').indexOf('|'+v+'|')>-1;}
  function apply(){
    items.forEach(function(el){el.classList.toggle('is-off',!(has(el,'use',st.use)&&has(el,'model',st.model)&&has(el,'agent',st.agent)&&has(el,'plat',st.plat)));});
    groups.forEach(function(g){var n=g.querySelectorAll('[data-f]:not(.is-off)').length;g.classList.toggle('is-off',!n);
      var c=g.querySelector('.cat .cnt'); if(c) c.textContent=n;});
    secs.forEach(function(s){var n=s.querySelectorAll('[data-f]:not(.is-off)').length;s.classList.toggle('is-empty',!n);
      var c=s.querySelector('.sec-count .cnt'); if(c) c.textContent=n;});
    if(top) top.classList.toggle('is-off', st.use!=='all'||st.model!=='all'||st.agent!=='all'||st.plat!=='all');
  }
  tabs.forEach(function(t){t.addEventListener('click',function(){st.use=t.getAttribute('data-use');
    tabs.forEach(function(x){x.setAttribute('aria-selected',x===t?'true':'false');});apply();});});
  chips.forEach(function(c){c.addEventListener('click',function(){var k=c.getAttribute('data-k'),v=c.getAttribute('data-v');
    st[k]=(st[k]===v)?'all':v;
    chips.forEach(function(x){if(x.getAttribute('data-k')===k)x.setAttribute('aria-pressed',x.getAttribute('data-v')===st[k]?'true':'false');});apply();});});
  var sorts=document.querySelectorAll('.sorter .chip');
  document.querySelectorAll('.wall, ol.items, ol.rows').forEach(function(list){
    Array.prototype.forEach.call(list.children,function(li,i){li.setAttribute('data-ord',i);});});
  sorts.forEach(function(b){b.addEventListener('click',function(){
    var mode=b.getAttribute('data-sort');
    sorts.forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});
    document.querySelectorAll('.wall, ol.items, ol.rows').forEach(function(list){
      var lis=Array.prototype.slice.call(list.children);
      lis.sort(function(a,c){
        if(mode==='new') return (+c.getAttribute('data-ts')||0)-(+a.getAttribute('data-ts')||0);
        if(mode==='hot') return (+c.getAttribute('data-score')||0)-(+a.getAttribute('data-score')||0);
        return (+a.getAttribute('data-ord'))-(+c.getAttribute('data-ord'));
      });
      lis.forEach(function(li){list.appendChild(li);});
    });
  });});
  apply();
  function copyText(t){
    if(navigator.clipboard&&window.isSecureContext) return navigator.clipboard.writeText(t);
    return new Promise(function(ok,fail){var ta=document.createElement('textarea');ta.value=t;ta.setAttribute('readonly','');
      ta.style.position='fixed';ta.style.opacity='0';document.body.appendChild(ta);ta.select();
      try{document.execCommand('copy')?ok():fail();}catch(e){fail(e);}document.body.removeChild(ta);});
  }
  document.addEventListener('click',function(ev){
    var b=ev.target.closest&&ev.target.closest('.copy'); if(!b) return;
    ev.preventDefault();
    copyText(b.getAttribute('data-copy')).then(function(){b.textContent='已复制 ✓';b.classList.add('ok');},
      function(){b.textContent='复制失败';})
    .then(function(){setTimeout(function(){b.textContent='复制';b.classList.remove('ok');},1500);});
  });
})();
"""


def _esc(text: Any) -> str:
    return html.escape(str(text or ""))


# Glossary state for the page being rendered: each term is explained on its first appearance only.
_GLOSS: dict[str, Any] = {"terms": {}, "seen": set(), "re": None}


def _set_glossary(terms: dict[str, str]) -> None:
    _GLOSS["terms"] = {k.lower(): (k, v) for k, v in terms.items()}
    _GLOSS["seen"] = set()
    if terms:
        alts = sorted((re.escape(k) for k in terms), key=len, reverse=True)
        _GLOSS["re"] = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(alts) + r")(?![A-Za-z0-9])", re.IGNORECASE)
    else:
        _GLOSS["re"] = None


def _txt(text: str) -> str:
    """_inline plus glossary tooltips (first occurrence of each term on the page)."""
    out = _inline(text)
    rx = _GLOSS["re"]
    if rx is None:
        return out

    def sub(m: "re.Match[str]") -> str:
        key = m.group(1).lower()
        if key in _GLOSS["seen"] or key not in _GLOSS["terms"]:
            return m.group(0)
        _GLOSS["seen"].add(key)
        return f'<abbr class="gl" title="{_esc(_GLOSS["terms"][key][1])}">{m.group(0)}</abbr>'

    # Only replace in text outside tags.
    parts = re.split(r"(<[^>]+>)", out)
    return "".join(part if part.startswith("<") else rx.sub(sub, part) for part in parts)


_CST = timezone(timedelta(hours=8))


def _when(e: RadarEntry) -> tuple[int, str]:
    """(epoch seconds, 'MM-DD HH:MM' Beijing time) from the entry's source timestamp."""
    try:
        dt = datetime.fromisoformat(e.ts)
    except ValueError:
        return 0, ""
    return int(dt.timestamp()), dt.astimezone(_CST).strftime("%m-%d %H:%M")


def _attrs(e: RadarEntry) -> str:
    ts, _ = _when(e)
    return (
        f' data-f data-use="{_esc("|".join(e.uses))}" data-model="{_esc("|".join(e.models))}"'
        f' data-agent="{_esc("|".join(e.agents))}" data-plat="{_esc(e.platform)}"'
        f' data-ts="{ts}" data-score="{round(e.score, 1)}"'
    )


def _links(links: list[Any]) -> str:
    inner = "".join(
        f'<a href="{_esc(lk.url)}" target="_blank" rel="noopener noreferrer">{_esc(lk.label or "原文")} ↗</a>'
        for lk in links
    )
    return f'<div class="links">{inner}</div>' if inner else ""


_MD_MARKS = re.compile(r"[*`]+")


def copy_text(title: str, links: list[Any]) -> str:
    """Plain text for the 复制 button: title, then one 'label：url' line per link."""
    lines = [_MD_MARKS.sub("", title).strip()]
    lines += [f"{lk.label or '原文'}：{lk.url}" for lk in links if lk.url]
    return "\n".join(lines)


def _copy_btn(title: str, links: list[Any]) -> str:
    return (f'<button class="copy" type="button" data-copy="{_esc(copy_text(title, links))}"'
            f' aria-label="复制标题和链接">复制</button>')


def _thumb(e: RadarEntry, media: dict[str, str]) -> str:
    for lk in e.links:
        t = media.get(media_key(lk.url))
        if t:
            return (
                f'<a class="thumb" href="{_esc(lk.url)}" target="_blank" rel="noopener noreferrer" tabindex="-1" aria-hidden="true">'
                f'<img src="{_esc(t)}" alt="" loading="lazy" referrerpolicy="no-referrer"></a>'
            )
    return ""


def _tags(e: RadarEntry, use_labels: dict[str, str]) -> str:
    out = [f'<span class="tg tg-use">{_esc(use_labels.get(u, u))}</span>' for u in e.uses]
    out += [f'<span class="tg tg-model">{_esc(m)}</span>' for m in e.models]
    out += [f'<span class="tg tg-agent">{_esc(a)}</span>' for a in e.agents]
    return f'<div class="tags">{"".join(out)}</div>' if out else ""


def _tagline(e: RadarEntry, prefix: str = "") -> str:
    _, when = _when(e)
    date = f' · <time class="when">{when}</time>' if when else ""
    return (
        f'<p class="tagline">{_copy_btn(e.title, e.links)}{prefix}<span class="tg tg-plat">{_esc(e.platform or "网站")}</span>'
        f"{_esc(e.source)}{date}{_level_badge(e)}</p>"
    )


def _route(steps: list[str]) -> str:
    if not steps:
        return ""
    chain = '<span class="arr">→</span>'.join(f'<span class="step">{_esc(s)}</span>' for s in steps)
    return f'<p class="route"><span class="lbl">技术路线</span>{chain}</p>'


def _entry_body(e: RadarEntry, fold: bool = False) -> str:
    """Plain-language lines first; the technical description goes into a fold."""
    out = []
    lead = e.plain or e.summary
    if lead:
        out.append(f'<p class="lead">{_txt(lead)}</p>')
    if e.relevance:
        out.append(f'<p class="rel">{_txt(e.relevance)}</p>')
    if e.endorsement:
        out.append(f'<p class="quote">{_txt(e.endorsement)}</p>')
    detail = []
    if e.plain and e.summary and e.summary != e.plain:
        detail.append(f'<p class="aside"><b>原文要点</b>　{_txt(e.summary)}</p>')
    if e.how and not e.pipeline:
        detail.append(f'<p class="aside"><b>怎么做的</b>　{_txt(e.how)}</p>')
    if e.why and not e.relevance:
        detail.append(f'<p class="aside"><b>为什么推给你</b>　{_txt(e.why)}</p>')
    if detail:
        if fold:
            out.append(f'<details class="fold"><summary>看细节</summary>{"".join(detail)}</details>')
        else:
            out.extend(detail)
    return "".join(out)


def _level_badge(e: RadarEntry) -> str:
    return f' · <span class="lv lv-{_esc(e.level)}">{_esc(e.level)}</span>' if e.level else ""


def _rows(group: list[RadarEntry], use_labels: dict[str, str]) -> str:
    """Compact one-block rows for text-only entries: what it is, why it matters, details folded."""
    out = []
    for e in group:
        kind = {"update": "更新", "opinion": "观点", "work": "作品"}.get(e.kind, "技巧")
        first = e.links[0].url if e.links else "#"
        out.append(
            f'<li class="row"{_attrs(e)}>'
            + _tagline(e, f'<span class="topic">{kind}</span> · ')
            + f'<p class="row-title"><a href="{_esc(first)}" target="_blank" rel="noopener noreferrer">{_txt(e.title)}</a></p>'
            + _entry_body(e, fold=True)
            + _tags(e, use_labels)
            + "</li>"
        )
    return "".join(out)


def _keypoints(points: list[str], title: str = "要点") -> str:
    if not points:
        return ""
    lis = "".join(f"<li>{_txt(p)}</li>" for p in points)
    return f'<ul class="keypoints"><li class="h">{_esc(title)}</li>{lis}</ul>'


def _section(key: str, no: str, title: str, note: str, body: str, count: int, filterable: bool = True) -> str:
    flt = " data-filterable" if filterable else ""
    return (
        f'<section class="sec sec-{key}" id="sec-{key}" aria-labelledby="h-{key}"{flt}>'
        f'<div class="sec-head"><span class="sec-no">{no}</span><h2 id="h-{key}">{_esc(title)}</h2>'
        f'<span class="sec-count"><span class="cnt">{count}</span> 条</span></div><p class="sec-note">{_esc(note)}</p>{body}'
        f'<p class="none">这个筛选条件下今天没有内容。</p></section>'
    )


def render_radar_page(
    doc: RadarDoc,
    *,
    taxonomy: dict[str, Any],
    media: dict[str, str] | None = None,
    raw_items: list[Any] | None = None,
    prev_date: str | None = None,
    archive_href: str = "index.html",
    research_href: str | None = None,
    backfill_href: str | None = None,
    month_days: list[tuple[str, str, int, str]] | None = None,
    date_label: str | None = None,
    kicker: str | None = None,
    top_limit: int = 3,
    page_title: str | None = None,
    raw_count: int | None = None,
    menu_html: str = "",
    prev_href: str | None = None,
    next_href: str | None = None,
    raw_page_href: str | None = None,
    glossary: dict[str, str] | None = None,
) -> str:
    _set_glossary(glossary or {})
    media = media or {}
    raw_items = raw_items or []
    uses = [(u["key"], u.get("label") or u["key"]) for u in taxonomy.get("uses") or []]
    use_labels = dict(uses)

    works = [e for e in doc.entries if e.kind == "work"]
    tips = [e for e in doc.entries if e.kind in ("tip", "update")]
    opinions = [e for e in doc.entries if e.kind == "opinion"]
    # "Read first" picks: plain-language, non-developer entries (back-filled raw works have no plain text).
    readable = [e for e in doc.entries if e.level != "开发者" and e.plain] or [
        e for e in doc.entries if e.level != "开发者"] or doc.entries
    tops = [e for e in readable if e.top][:top_limit]
    for e in sorted(readable, key=lambda x: (x.kind != "work", -x.score)):
        if len(tops) >= top_limit:
            break
        if e not in tops:
            tops.append(e)

    # ---- tabs and facet chips (only values that occur today)
    use_counts = {k: sum(1 for e in doc.entries if k in e.uses) for k, _ in uses}
    tabs = ['<button class="tab" type="button" role="tab" data-use="all" aria-selected="true">全部</button>']
    tabs += [
        f'<button class="tab" type="button" role="tab" data-use="{_esc(k)}" aria-selected="false">{_esc(lbl)}'
        f'<span class="n">{use_counts[k]}</span></button>'
        for k, lbl in uses
        if use_counts.get(k)
    ]

    def chips(kind: str, values: list[str]) -> str:
        return "".join(
            f'<button class="chip" type="button" data-k="{kind}" data-v="{_esc(v)}" aria-pressed="false">{_esc(v)}</button>'
            for v in values
        )

    model_vals = [m for m in (taxonomy.get("models") or {}) if any(m in e.models for e in doc.entries)]
    agent_vals = [a for a in (taxonomy.get("agents") or {}) if any(a in e.agents for e in doc.entries)]
    plat_vals = [p for p in _PLATFORM_ORDER if any(e.platform == p for e in doc.entries)]
    rows = []
    if model_vals:
        rows.append(f'<div class="facets" role="group" aria-label="按模型筛选"><span class="lab">模型</span>{chips("model", model_vals)}</div>')
    if agent_vals:
        rows.append(f'<div class="facets" role="group" aria-label="按 Agent 筛选"><span class="lab">Agent</span>{chips("agent", agent_vals)}</div>')
    if plat_vals:
        rows.append(f'<div class="facets" role="group" aria-label="按来源筛选"><span class="lab">来源</span>{chips("plat", plat_vals)}</div>')
    legend = (
        '<p class="legend">标签颜色：<span class="tg tg-use">用途</span><span class="tg tg-model">模型</span>'
        '<span class="tg tg-agent">Agent</span><span class="tg tg-plat">来源平台</span></p>'
    )

    top_html = ""
    if tops:
        lis = "".join(
            f'<li><span class="no">{i:02d}</span><span><a href="{_esc(e.links[0].url if e.links else "#")}" '
            f'target="_blank" rel="noopener noreferrer">{_inline(e.title)}</a>'
            f'<span class="why"><span class="tg tg-plat">{_esc(e.platform)}</span>{_esc(e.source)}'
            f'{(" · " + _esc(e.why)) if e.why else ""}</span></span></li>'
            for i, e in enumerate(tops, 1)
        )
        top_title = "今天先看这 3 条" if top_limit == 3 else f"最值得回看的 {len(tops)} 条"
        top_html = f'<div id="top3"><p class="kicker" style="margin-top:var(--s4)">{top_title}</p><ol class="top3">{lis}</ol></div>'

    # ---- work wall grouped by category
    order = list(WORK_CATEGORIES[:-1]) + sorted({e.category for e in works} - set(WORK_CATEGORIES)) + ["其他"]
    groups_html = []
    for cat in order:
        group = [e for e in works if (e.category or "其他") == cat]
        if not group:
            continue
        with_img = [e for e in group if _thumb(e, media)]
        no_img = [e for e in group if not _thumb(e, media)]
        cards = "".join(
            f'<li class="work"{_attrs(e)}>{_thumb(e, media)}{_tagline(e)}'
            f"<h3>{_txt(e.title)}</h3>{_entry_body(e, fold=True)}{_route(e.pipeline)}{_tags(e, use_labels)}{_links(e.links)}</li>"
            for e in with_img
        )
        plain_rows = _rows(no_img, use_labels)
        groups_html.append(
            f'<div class="catgroup"><p class="cat"><b>{_esc(_CATEGORY_LABEL.get(cat, cat))}</b><span class="cnt">{len(group)}</span> 个</p>'
            + (f'<ul class="wall">{cards}</ul>' if cards else "")
            + (f'<ol class="rows">{plain_rows}</ol>' if plain_rows else "")
            + "</div>"
        )

    def list_items(group: list[RadarEntry], with_thumb: bool) -> str:
        """Plain rows for readers; developer-level entries folded into one collapsed block."""
        easy = [e for e in group if e.level != "开发者"]
        dev = [e for e in group if e.level == "开发者"]
        out = f'<ol class="rows narrow">{_rows(easy, use_labels)}</ol>' if easy else ""
        if dev:
            out += (
                f'<details class="devzone"><summary>开发者向 · {len(dev)} 条'
                f'<span class="hint">更新日志、API、工程讨论，默认收起</span></summary>'
                f'<ol class="rows narrow">{_rows(dev, use_labels)}</ol></details>'
            )
        return out

    agent_html = "".join(
        f'<li class="agent"><h3>{_copy_btn(c.agent + "：" + c.change, c.links)}<span class="tg tg-agent">{_esc(c.agent)}</span></h3><p>{_txt(c.change)}</p>'
        + (f'<p class="tip">技巧：{_txt(c.tip)}</p>' if c.tip else "")
        + _links(c.links)
        + "</li>"
        for c in doc.agent_cards
    )

    action_html = "".join(
        f'<li class="item" data-f data-use="{_esc(a.use)}" data-model="" data-agent="" data-plat="">'
        f'<p class="tagline">{_copy_btn(a.title, a.links)}<span class="idx">{i:02d}</span>'
        + (f' · <span class="tg tg-use">{_esc(use_labels.get(a.use, a.use))}</span>' if a.use else " · ")
        + f'{_esc(a.direction)}{(" · " + _esc(a.time)) if a.time else ""}</p>'
        f"<h3>{_inline(a.title)}</h3>"
        + (f'<p class="step"><b>第一步</b>　{_txt(a.first_step)}</p>' if a.first_step else "")
        + _links(a.links)
        + "</li>"
        for i, a in enumerate(doc.actions, 1)
    )

    sections: list[str] = []
    n = 0

    def nxt() -> str:
        nonlocal n
        n += 1
        return f"{n:02d}"

    if works:
        sections.append(_section(
            "works", nxt(), "作品墙", "社区用 AI 做出了什么，按类别分组；官方号点名过的排在前面。",
            _keypoints(doc.summaries.get("works", [])) + "".join(groups_html), len(works)))
    if doc.routes:
        routes = "".join(f"<li>{_txt(r)}</li>" for r in doc.routes)
        sections.append(_section("routes", nxt(), "今日技术路线", "今天的作品里反复出现的做法，可以直接照着搭。",
                                 f'<ul class="routes">{routes}</ul>', len(doc.routes), filterable=False))
    if tips:
        sections.append(_section(
            "tips", nxt(), "使用技巧与信息差", "Agent 工具的新用法、实质变化和可以照做的教程。",
            _keypoints(doc.summaries.get("tips", [])) + list_items(tips, True), len(tips)))
    if doc.agent_cards:
        sections.append(_section(
            "agents", nxt(), "Agent 工具动态", "每个工具一张卡：最近的变化和一条技巧。额度重置看 aihot。",
            _keypoints(doc.summaries.get("agents", [])) + f'<ul class="agents">{agent_html}</ul>',
            len(doc.agent_cards), filterable=False))
    if opinions:
        sections.append(_section("opinions", nxt(), "观点与讨论", "圈子里值得知道的看法和争论。",
                                 list_items(opinions, False), len(opinions)))
    if month_days:
        rows_html = "".join(
            f'<li><span class="no">{d[5:]}</span><span><a href="{_esc(href)}">{_inline(ov or d)}</a>'
            f'<span class="why">{n} 条</span></span></li>'
            for d, ov, n, href in month_days
        )
        sections.append(_section("days", nxt(), "每日一期", "按天回看，每期都是当天单独生成并核对过的早报。",
                                 f'<ol class="top3">{rows_html}</ol>', len(month_days), filterable=False))
    if doc.actions:
        sections.append(_section("actions", nxt(), "我能怎么用", "按你的画像挑的下一步，可以直接动手。",
                                 f'<ol class="items narrow">{action_html}</ol>', len(doc.actions)))

    nav = [f'<a href="#sec-{k}">{t}</a>' for k, t, cond in (
        ("works", "作品墙", works), ("tips", "技巧与信息差", tips), ("agents", "Agent 工具", doc.agent_cards),
        ("actions", "我能怎么用", doc.actions)) if cond]
    if raw_page_href:
        nav.append(f'<a href="{_esc(raw_page_href)}">原始素材</a>')
    elif raw_items:
        nav.append('<a href="#sec-raw">全量</a>')
    if not menu_html:
        nav.append(f'<a href="{_esc(archive_href)}">往期</a>')
    if research_href and not menu_html:
        nav.append(f'<a href="{_esc(research_href)}">30 天调研</a>')
    if backfill_href and not menu_html:
        m = re.search(r"(\d{4})-(\d{2})", backfill_href)
        nav.append(f'<a href="{_esc(backfill_href)}">{int(m.group(2)) if m else ""} 月回溯</a>')
    if month_days:
        nav.insert(0, '<a href="#sec-days">每日一期</a>')
    nav.append('<a class="ext" href="https://aihot.news/" target="_blank" rel="noopener noreferrer">aihot ↗</a>')

    month_day = doc.date[5:].replace("-", ".") if len(doc.date) >= 10 else doc.date
    window = doc.window_text.split("（")[0] if doc.window_text else ""
    prev = f'<a href="{_esc(prev_date)}-briefing.html">上一期 {_esc(prev_date)}</a> · ' if prev_date and not prev_href else ""
    pager = ""
    if prev_href or next_href:
        left = f'<a href="{_esc(prev_href)}">‹ 前一天</a>' if prev_href else '<span class="off">‹ 前一天</span>'
        right = f'<a href="{_esc(next_href)}">后一天 ›</a>' if next_href else '<span class="off">后一天 ›</span>'
        pager = f'<div class="pager">{left}{right}</div>'
    aihot = "".join(f'<a href="{u}" target="_blank" rel="noopener noreferrer">{t} ↗</a>' for t, u in _AIHOT_LINKS)
    stats = (
        ("" if month_days else f"<li>约 <b>{reading_minutes(doc)}</b> 分钟读完</li>")
        + f"<li>作品 <b>{len(works)}</b></li><li>技巧与信息差 <b>{len(tips)}</b></li>"
        + (f'<li><a href="{_esc(raw_page_href)}">原始 <b>{raw_count if raw_count is not None else len(raw_items)}</b> 条 ›</a></li>'
           if raw_page_href else f"<li>原始 <b>{raw_count if raw_count is not None else len(raw_items)}</b> 条</li>")
        + f"<li>核验 <b>{_esc(doc.check_summary)}</b></li>"
        + (f"<li>模型 <b>{_esc(doc.model)}</b>"
           + (f" · 约 ${float(doc.usage['est_usd']):.3f}" if isinstance(doc.usage.get("est_usd"), (int, float)) else "")
           + "</li>" if doc.model else "")
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(page_title or ("AI Radar 每日情报 · " + doc.date))}</title>
<style>{CSS}</style>
</head>
<body{' class="has-menu"' if menu_html else ''}>
{menu_html}
<header class="topbar"><div class="wrap">{'<label class="menu-btn" for="menu-t">目录</label>' if menu_html else ''}<a class="brand" href="index.html">AI RADAR</a><nav aria-label="板块导航">{''.join(nav)}</nav></div></header>
<main class="wrap">
  <div class="head">
    {pager}
    <p class="kicker">{_esc(kicker) if kicker else "每日情报 · " + _esc(doc.date[:4]) + ((" · " + _esc(window)) if window else "") + ' · 和 <a href="https://aihot.news/" target="_blank" rel="noopener noreferrer">aihot ↗</a> 互补'}</p>
    <p class="date">{_esc(date_label or month_day)}</p>
    <p class="overview narrow">{_inline(doc.overview)}</p>
    <ul class="stats">{stats}</ul>
    <div class="tabs" role="tablist" aria-label="按用途切换"><span class="lab">我想做</span>{''.join(tabs)}</div>
    <details class="fpanel"><summary>筛选与排序<span class="hint">模型 · Agent · 来源 · 最新 / 最热</span></summary>
    {''.join(rows)}
    {legend}
    <div class="sorter" role="group" aria-label="排序"><span class="lab">排序</span>
      <button class="chip" type="button" data-sort="default" aria-pressed="true">推荐</button>
      <button class="chip" type="button" data-sort="new" aria-pressed="false">最新</button>
      <button class="chip" type="button" data-sort="hot" aria-pressed="false">最热</button></div>
    </details>
    {top_html}
  </div>
  {''.join(sections)}
  {"" if raw_page_href else _render_raw(raw_items)}
  <section class="sec" aria-label="aihot 已有的功能"><p class="sec-note">这些 aihot 已经做得很好，直接去看：</p><div class="out">{aihot}</div></section>
</main>
<footer><div class="wrap">{prev}<a href="{_esc(doc.date)}-raw.md">本期原始素材</a> · 风格：极简主义</div></footer>
<script>{SCRIPT}</script>
</body>
</html>
"""
