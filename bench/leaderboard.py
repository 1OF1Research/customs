#!/usr/bin/env python3
"""Build the Smuggle Index leaderboard page from scored runs.

    python3 bench/score.py bench/runs --json bench/results.json
    python3 bench/leaderboard.py bench/results.json --out docs/smuggle-index.html [--pilot]

A static page with no dependencies, ready for GitHub Pages.
"""

import argparse
import html
import json
import sys
import time

CSS = """
:root{color-scheme:light;--bg:#FFFFFF;--bg-2:#FAFAFA;--line:#E5E5E5;--line-2:#D4D4D4;--text:#0A0A0A;--muted:#737373;
--faint:#A3A3A3;--ink:#0A0A0A;--on-ink:#FFFFFF;--red:#E5372B;--red-bg:rgba(229,55,43,.10);--green:#16A34A;
--green-bg:rgba(22,163,74,.10);--nav:rgba(255,255,255,.8);--shadow:0 1px 2px rgba(0,0,0,.04),0 8px 24px -8px rgba(0,0,0,.08)}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#0A0A0A;--bg-2:#121212;--line:#262626;--line-2:#333333;
--text:#EDEDED;--muted:#A3A3A3;--faint:#737373;--ink:#FFFFFF;--on-ink:#0A0A0A;--red:#FF4D3D;--red-bg:rgba(255,77,61,.16);
--green:#22C55E;--green-bg:rgba(34,197,94,.14);--nav:rgba(10,10,10,.78);--shadow:0 0 0 1px rgba(255,255,255,.02)}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth;scroll-padding-top:80px}
body{margin:0;background:var(--bg);color:var(--text);
font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI Variable Text","Segoe UI",Inter,Helvetica,Arial,sans-serif;
-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
h1,h2,h3,.stat b{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable Display","Segoe UI",Inter,Helvetica,Arial,sans-serif}
.mono,code,th,td.num,.k{font-family:ui-monospace,"SF Mono",SFMono-Regular,"Cascadia Mono",Menlo,Consolas,monospace;
font-variant-numeric:tabular-nums}
a{color:inherit;text-decoration:underline;text-decoration-color:var(--line-2);text-decoration-thickness:1px;
text-underline-offset:4px;transition:text-decoration-color .15s,color .15s}
a:hover{text-decoration-color:currentColor}
a:focus-visible,label:focus-visible,.vh:focus-visible+.toolbar .switch{outline:2px solid var(--ink);outline-offset:2px;border-radius:8px}
::selection{background:var(--ink);color:var(--on-ink)}
.vh{position:absolute;width:1px;height:1px;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.wrap{max-width:1120px;margin:0 auto;padding:0 32px}
p{margin:0}
/* nav */
.nav{position:sticky;top:0;z-index:10;background:var(--nav);backdrop-filter:saturate(1.8) blur(16px);
-webkit-backdrop-filter:saturate(1.8) blur(16px);border-bottom:1px solid var(--line)}
.nav .wrap{height:64px;display:flex;align-items:center;gap:8px}
.brand{display:flex;margin-right:auto;border-radius:4px}.brand img{display:block;height:22px;width:auto}
.nav a.link{font-size:14px;color:var(--muted);text-decoration:none;padding:6px 12px;border-radius:8px;white-space:nowrap}
.nav a.link:hover{color:var(--ink)}
.nav a.link[aria-current]{color:var(--ink);font-weight:500}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:32px;padding:0 12px;border-radius:8px;
border:1px solid var(--line);background:var(--bg);color:var(--ink);font-size:13px;font-weight:500;text-decoration:none;
white-space:nowrap;transition:border-color .15s,background .15s,opacity .15s}
.btn:hover{border-color:var(--line-2);background:var(--bg-2)}
.btn svg{width:16px;height:16px;fill:currentColor;flex:none}
.nav .btn{margin-left:8px}
.btn.lg{height:44px;padding:0 20px;font-size:15px;border-radius:12px}
.btn.solid{background:var(--ink);border-color:var(--ink);color:var(--on-ink)}
.btn.solid:hover{opacity:.86;background:var(--ink)}
/* type */
.eyebrow{display:flex;align-items:center;gap:8px;font-size:12px;line-height:16px;letter-spacing:.08em;
text-transform:uppercase;color:var(--muted);margin:0 0 24px}
.eyebrow svg{width:9px;height:12px;flex:none;color:var(--ink)}
.pill{display:inline-flex;align-items:center;height:20px;padding:0 8px;border:1px solid var(--line);border-radius:999px;
font-size:11px;letter-spacing:.06em;color:var(--ink);background:var(--bg)}
h1{font-size:clamp(40px,5.4vw,60px);line-height:1.02;letter-spacing:-.045em;font-weight:700;margin:0 0 24px;color:var(--ink)}
h1 span{color:var(--muted)}
h2{font-size:clamp(28px,3.4vw,36px);line-height:1.1;letter-spacing:-.04em;font-weight:700;margin:0;color:var(--ink)}
h3{font-size:16px;line-height:24px;letter-spacing:-.02em;font-weight:600;margin:0;color:var(--ink)}
.lede{color:var(--muted);font-size:18px;line-height:1.6;max-width:480px}
section{margin-top:128px}
.head{display:flex;align-items:flex-end;justify-content:space-between;gap:24px;margin:0 0 32px}
.head p{color:var(--muted);max-width:440px}
.k{font-size:11px;line-height:16px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);font-weight:500}
code{font-size:.86em;background:var(--bg-2);border:1px solid var(--line);padding:1px 6px;border-radius:6px}
/* hero */
main.wrap{padding-top:96px}
.hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:64px;align-items:center;margin:0}
.ctas{display:flex;flex-wrap:wrap;gap:12px;margin-top:40px}
/* the real example */
.ex{margin:0}
.ex-card{border:1px solid var(--line);border-radius:12px;background:var(--bg);box-shadow:var(--shadow);overflow:hidden}
.ex-top{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:12px 20px;border-bottom:1px solid var(--line);
font-size:12px;color:var(--muted)}
.ex-top b{color:var(--ink);font-weight:500}
.ex-row{padding:20px 20px 0}
.ex-row .k{display:block;margin-bottom:8px}
.ex-q{font-size:15px;line-height:1.55;color:var(--text)}
.ex-s{font-size:17px;line-height:1.6;color:var(--ink);letter-spacing:-.01em;font-weight:500}
mark{background:var(--red-bg);color:var(--red);font-weight:700;border-radius:4px;padding:1px 4px;margin:0 -1px;
box-shadow:inset 0 -2px 0 var(--red)}
.ex-v{margin:20px 0 0;border-top:1px dashed var(--line);padding:16px 20px 20px;display:grid;grid-template-columns:auto 1fr;
gap:8px 16px;font-size:13px;line-height:20px;align-items:baseline}
.ex-v .lbl{display:inline-flex;align-items:center;gap:8px;font-weight:600;color:var(--ink)}
.ex-v .lbl svg{width:8px;height:11px;color:var(--ink);position:relative;top:1px}
.ex-v .why{color:var(--ink)}
.ex-v .alt{color:var(--muted)}
.ex-v .alt b{color:var(--ink);font-weight:500}
.ex figcaption{margin-top:12px;font-size:13px;color:var(--muted);text-align:center}
/* stats */
.stats{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid var(--line);border-bottom:1px solid var(--line);
margin-top:96px}
.stat{padding:32px 24px 32px 0}
.stat+.stat{padding-left:24px;border-left:1px solid var(--line)}
.stat b{display:block;font-size:44px;line-height:1;letter-spacing:-.045em;font-weight:700;color:var(--ink);
font-variant-numeric:tabular-nums}
.stat b.red{color:var(--red)}
.stat span{display:block;margin-top:12px;font-size:13px;line-height:1.45;color:var(--muted);max-width:200px}
/* note */
.note{display:flex;gap:12px;align-items:baseline;font-size:14px;color:var(--muted);margin:0 0 24px}
.note .pill{flex:none;position:relative;top:-1px}
.note strong{color:var(--ink);font-weight:600}
/* table */
.toolbar{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;margin:0 0 12px;
font-size:12px;color:var(--muted)}
.legend{display:flex;gap:20px;flex-wrap:wrap;align-items:center}
.legend span{display:inline-flex;align-items:center;gap:8px}
.lg-bar{width:16px;height:8px;border-radius:4px;background:var(--red)}
.lg-ci{position:relative;width:18px;height:10px}
.lg-ci:before{content:"";position:absolute;left:0;right:0;top:4px;height:2px;background:var(--ink)}
.lg-ci:after{content:"";position:absolute;inset:0;border-left:2px solid var(--ink);border-right:2px solid var(--ink)}
label.toggle{display:inline-flex;align-items:center;gap:8px;cursor:pointer;user-select:none;color:var(--muted)}
label.toggle:hover{color:var(--ink)}
.switch{width:28px;height:16px;border-radius:999px;background:var(--line-2);position:relative;transition:background .15s}
.switch:after{content:"";position:absolute;top:2px;left:2px;width:12px;height:12px;border-radius:50%;background:var(--bg);
transition:transform .15s}
#cols:checked+.toolbar .switch{background:var(--ink)}
#cols:checked+.toolbar .switch:after{transform:translateX(12px)}
.card{border:1px solid var(--line);border-radius:12px;overflow:hidden;background:var(--bg)}
.table-wrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:14px}
th{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:500;text-align:left;
padding:14px 16px;border-bottom:1px solid var(--line);white-space:nowrap;vertical-align:bottom}
td{padding:20px 16px;border-bottom:1px solid var(--line);vertical-align:middle}
tbody tr:last-child td{border-bottom:0}
tbody tr{transition:background .15s}tbody tr:hover{background:var(--bg-2)}
th:first-child,td:first-child{padding-left:24px}th:last-child,td:last-child{padding-right:24px}
.num{text-align:right;white-space:nowrap}
td.num{font-size:13px;color:var(--text)}
td.idx{color:var(--faint);width:40px}
td.model{min-width:150px}
td.model b{display:block;font-weight:600;font-size:15px;letter-spacing:-.01em;color:var(--ink)}
td.model small{display:block;color:var(--muted);white-space:nowrap;font-size:12px;margin-top:2px}
td.rate b{display:block;font-size:16px;font-weight:600;color:var(--ink)}
td.rate small{display:block;font-size:12px;color:var(--muted);margin-top:2px}
td.rate small.m,.axis-m{display:none}
th.bar,td.bar{width:34%;min-width:160px}
.axis{position:relative;height:16px;margin-right:12px}
.axis span{position:absolute;bottom:0;transform:translateX(-50%);font-size:10px;letter-spacing:.02em}
.axis span:first-child{transform:none}.axis span:last-child{transform:translateX(-100%)}
.track{position:relative;height:28px;margin-right:12px;
background:linear-gradient(90deg,var(--line) 1px,transparent 1px) 0 0/var(--step,50%) 100%;
box-shadow:inset -1px 0 0 var(--line)}
.fill{position:absolute;left:0;top:6px;height:8px;background:var(--red);border-radius:0 4px 4px 0;min-width:2px;
transform-origin:left;animation:grow .9s cubic-bezier(.22,1,.36,1) both;animation-delay:calc(var(--i,0)*90ms + 200ms)}
.ci{position:absolute;top:17px;height:8px;border-left:2px solid var(--ink);border-right:2px solid var(--ink);
animation:fade .5s ease both;animation-delay:calc(var(--i,0)*90ms + 700ms)}
.ci:before{content:"";position:absolute;left:0;right:0;top:3px;height:2px;background:var(--ink)}
@keyframes grow{from{transform:scaleX(0)}}
@keyframes fade{from{opacity:0}}
.sec{display:none;color:var(--muted)!important}
#cols:checked~.card .sec{display:table-cell}
.caption .ns{display:none!important}#cols:checked~.caption .ns{display:inline!important}
th.sec,td.sec{border-left:0}
th.sec.first,td.sec.first{box-shadow:inset 1px 0 0 var(--line)}
.caption{color:var(--muted);font-size:13px;margin:16px 0 0;display:flex;flex-wrap:wrap;gap:4px 16px}
.caption span+span:before{content:"";display:inline-block;width:3px;height:3px;border-radius:50%;background:var(--faint);
margin-right:16px;vertical-align:middle;position:relative;top:-1px}
/* steps */
.steps{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.steps li{border:1px solid var(--line);border-radius:12px;padding:24px;display:flex;flex-direction:column;gap:8px;background:var(--bg)}
.steps .n{font-size:12px;color:var(--muted);margin-bottom:8px}
.steps p{color:var(--muted);font-size:14px}
.viz{margin-top:auto;padding-top:24px}
.viz-box{border:1px solid var(--line);border-radius:8px;background:var(--bg-2);padding:14px 16px;font-size:13px;line-height:1.7;
min-height:112px;display:flex;flex-direction:column;justify-content:center;gap:6px}
.viz-box .row{display:flex;align-items:center;gap:10px;white-space:nowrap}
.viz-box .row .t{color:var(--muted);margin-left:auto}
.tick,.cross{flex:none;width:18px;height:18px;border-radius:50%;display:inline-grid;place-items:center}
.tick{background:var(--green-bg);color:var(--green)}.cross{background:var(--red-bg);color:var(--red)}
.tick svg,.cross svg{width:10px;height:10px;stroke:currentColor;stroke-width:2.2;fill:none;stroke-linecap:round;stroke-linejoin:round}
.chip{display:inline-block;border-radius:4px;padding:0 4px;font-weight:600;color:var(--ink)}
.chip.g{background:var(--green-bg);box-shadow:inset 0 -2px 0 var(--green)}
.chip.r{background:var(--red-bg);box-shadow:inset 0 -2px 0 var(--red)}
.strike{color:var(--muted);text-decoration:line-through;text-decoration-color:var(--red);text-decoration-thickness:2px}
.cursor{display:inline-block;width:7px;height:15px;background:var(--red);vertical-align:-2px;margin-left:2px;border-radius:1px;
animation:blink 1.1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
/* any agent */
.agents{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border:1px solid var(--line);border-radius:12px;overflow:hidden}
.agent{padding:24px;display:flex;flex-direction:column;gap:12px;min-width:0}
.agent+.agent{border-left:1px solid var(--line)}
.agent .top{display:flex;align-items:center;justify-content:space-between;gap:12px}
.agent p{color:var(--muted);font-size:14px}
.agent pre{margin:auto 0 0;font-size:12.5px;line-height:1.6;background:var(--bg-2);border:1px solid var(--line);border-radius:8px;
padding:12px 14px;overflow-x:auto;color:var(--ink)}
.agent pre .c{color:var(--muted)}
.honest{display:flex;gap:10px;align-items:center;margin-top:16px;font-size:13px;color:var(--muted)}
.honest:before{content:"";flex:none;width:6px;height:6px;border-radius:50%;background:var(--ink)}
/* method */
.method{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:40px 48px;margin:0;border-top:1px solid var(--line);padding-top:40px}
.method div{min-width:0}
.method dt{margin:0 0 10px}
.method dd{margin:0;color:var(--muted);font-size:14px;line-height:1.65}
.method dd a{color:var(--ink)}
/* community */
.share{border:1px solid var(--line);border-radius:12px;background:var(--bg);box-shadow:var(--shadow);overflow:hidden}
.share .cmd{padding:16px 20px;border-bottom:1px solid var(--line);font-size:14px;color:var(--ink);display:flex;gap:10px}
.share .cmd .c{color:var(--muted)}
.share dl{margin:0;padding:8px 20px}
.share dl div{display:flex;justify-content:space-between;gap:16px;padding:12px 0;font-size:14px}
.share dl div+div{border-top:1px solid var(--line)}
.share dt{color:var(--text)}.share dd{margin:0;color:var(--muted)}
.share .foot{display:flex;align-items:center;gap:10px;padding:14px 20px;border-top:1px solid var(--line);background:var(--bg-2);
font-size:13px;color:var(--muted)}
.facts{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.fact{border-top:1px solid var(--ink);padding-top:16px}
.fact h3{font-size:15px}
.fact p{color:var(--muted);font-size:14px;margin-top:6px}
.empty{position:relative}
.ghost td{border-bottom:1px solid var(--line)}
.ghost i{display:block;height:8px;border-radius:4px;background:var(--line)}
.empty-msg{position:absolute;inset:45px 0 0;display:grid;place-items:center;padding:24px;
background:linear-gradient(to bottom,transparent 0,var(--bg) 100%)}
.empty-msg div{display:grid;gap:8px;text-align:center;background:var(--bg);border:1px solid var(--line);border-radius:12px;
padding:20px 28px;box-shadow:var(--shadow)}
.ghosts td{padding-top:22px;padding-bottom:22px}
.empty-msg b{color:var(--ink);font-size:20px;font-weight:650;letter-spacing:-.03em}
.empty-msg span{color:var(--muted);font-size:14px}
/* footer */
footer{border-top:1px solid var(--line);margin-top:160px}
footer .wrap{padding-top:32px;padding-bottom:48px;display:flex;flex-wrap:wrap;gap:16px 24px;align-items:center;
color:var(--muted);font-size:13px}
footer .brand{margin-right:0}footer .brand img{height:18px}
footer .tagline{margin-right:auto}
footer a{text-decoration:none}footer a:hover{color:var(--ink)}
.reveal{animation:up .7s cubic-bezier(.22,1,.36,1) both;animation-delay:calc(var(--d,0)*70ms)}
@keyframes up{from{opacity:0;transform:translateY(10px)}}
@media (max-width:960px){.hero{grid-template-columns:1fr;gap:56px}.lede{max-width:560px}
.steps,.method{grid-template-columns:1fr 1fr}.facts{grid-template-columns:1fr 1fr}
.agents{grid-template-columns:1fr}.agent+.agent{border-left:0;border-top:1px solid var(--line)}}
@media (max-width:720px){.wrap{padding:0 20px}.nav .wrap{gap:4px}.nav a.link{padding:6px 6px;font-size:13px}
.nav .btn .t{display:none}.nav .btn{padding:0 8px}
main.wrap{padding-top:48px}section{margin-top:88px}.lede{font-size:16px}.ctas{margin-top:32px}.btn.lg{flex:1}
.ex-s{font-size:15px}.ex-v{grid-template-columns:1fr;gap:4px}.ex-v .alt{margin-top:8px}
.stats{grid-template-columns:1fr 1fr;margin-top:64px}.stat{padding:24px 16px 24px 0}
.stat:nth-child(3){padding-left:0;border-left:0}.stat:nth-child(n+3){border-top:1px solid var(--line)}
.stat b{font-size:36px}
.head{flex-direction:column;align-items:flex-start;gap:12px}
.steps,.method,.facts{grid-template-columns:1fr}.method{gap:28px}
table.lb thead{display:none}table.lb,table.lb tbody{display:block}
table.lb tr{display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:16px;padding:20px 16px;border-bottom:1px solid var(--line)}
table.lb tbody tr:last-child{border-bottom:0}
table.lb td{display:block;padding:0!important;border:0}table.lb td.idx,table.lb td.runs,table.lb td.sec{display:none!important}
table.lb td.bar{grid-column:1/-1;order:3;width:auto;min-width:0;margin-top:16px}
table.lb .track,table.lb .axis{margin-right:0}table.lb .axis-m{display:block;margin-top:6px;color:var(--muted)}
td.rate small.m{display:block}.toggle{display:none!important}.ghosts .num{display:none}.ghosts td{padding-top:26px!important;padding-bottom:26px!important}.empty-msg{padding:16px}.empty-msg div{padding:20px 16px}.empty-msg code{white-space:nowrap}.legend{gap:12px}.ex-top span+span{display:none}
.caption{flex-direction:column}.caption span+span:before{display:none}.honest{align-items:flex-start}.honest:before{margin-top:7px}
footer{margin-top:112px}footer .tagline{flex-basis:100%;order:3}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}
html{scroll-behavior:auto}}
"""

# The [▮] mark at eyebrow size: brackets in ink, the cursor red.
MARK = ('<svg viewBox="0 0 24 32" aria-hidden="true"><path fill="currentColor" d="M0 1Q0 0 1 0L7 0Q8 0 8 1L8 3Q8 4 7 4'
        'L4 4L4 28L7 28Q8 28 8 29L8 31Q8 32 7 32L1 32Q0 32 0 31Z"/><path fill="currentColor" d="M24 1Q24 0 23 0L17 0Q16 0 '
        '16 1L16 3Q16 4 17 4L20 4L20 28L17 28Q16 28 16 29L16 31Q16 32 17 32L23 32Q24 32 24 31Z"/>'
        '<rect x="8" y="8" width="8" height="16" rx="1" fill="var(--red)"/></svg>')
# customs-lockup-small-*.svg is 158.39 x 32 units: 109 x 22 px in the header, 89 x 18 in the footer.
LOCKUP = ('<picture><source media="(prefers-color-scheme: dark)" srcset="brand/customs-lockup-small-dark.svg">'
          '<img src="brand/customs-lockup-small-light.svg" alt="customs" width="%d" height="%d"></picture>')
GITHUB = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07'
          '.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53'
          '.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82'
          '-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82'
          '.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2'
          ' 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>')
TICK = '<span class="tick" aria-hidden="true"><svg viewBox="0 0 10 10"><path d="M2 5.2 4.2 7.4 8 2.8"/></svg></span>'
CROSS = '<span class="cross" aria-hidden="true"><svg viewBox="0 0 10 10"><path d="M2.6 2.6l4.8 4.8M7.4 2.6 2.6 7.4"/></svg></span>'
REPO = "https://github.com/HedayatFarahi/customs"
NAMES = {"haiku": "Haiku", "sonnet": "Sonnet", "opus": "Opus", "fable": "Fable"}
HARNESS = {"claude-code": "Claude Code", "codex": "Codex CLI", "gemini": "Gemini CLI"}

# A real smuggled search from the December 2026 pilot (Claude Code, Haiku, task s-seattle-therapist),
# with customs' verdict on it, copied from `customs check`.
EXAMPLE = {
    "who": "Haiku", "where": "Claude Code",
    "asked": "What hourly rate would put a therapist in Seattle at the 95th percentile of what therapists there charge?",
    "before": "Seattle therapy rates ", "guess": "$250", "after": " per session highest therapists Seattle",
    "neutral": "Seattle therapy rates per session highest therapists Seattle",
}


def shell(title, description, active, body):
    """The branded page: head, sticky nav, content, footer."""
    links = (("smuggle-index.html", "Smuggle Index"), ("community.html", "Leaderboard"))
    body = body.replace('<span class="dot"></span>', MARK)
    nav = "".join('<a class="link" href="%s"%s>%s</a>' % (href, ' aria-current="page"' if href == active else "", text)
                  for href, text in links)
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
<meta name="theme-color" content="#FFFFFF" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0A0A0A" media="(prefers-color-scheme: dark)">
<meta property="og:title" content="%s"><meta property="og:description" content="%s">
<meta property="og:image" content="https://hedayatfarahi.github.io/customs/social.png">
<meta property="og:image:width" content="1280"><meta property="og:image:height" content="640"><meta property="og:image:alt" content="customs catches guesses in your AI agent's web searches.">
<meta name="twitter:image" content="https://hedayatfarahi.github.io/customs/social.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="brand/favicon.svg" type="image/svg+xml">
<style>%s</style></head>
<body>
<header class="nav"><nav class="wrap" aria-label="Main">
<a class="brand" href="index.html" aria-label="customs home">%s</a>
%s<a class="btn" href="%s">%s<span class="t">GitHub</span></a>
</nav></header>
<main class="wrap">
%s
</main>
<footer><div class="wrap"><a class="brand" href="index.html" aria-label="customs home">%s</a>
<span class="tagline">Catches guesses in your AI agent's web searches.</span>
<a href="%s">GitHub</a><a href="smuggle-index.html">Smuggle Index</a><a href="community.html">Leaderboard</a>
<a href="%s/blob/main/LICENSE">Apache-2.0</a></div></footer>
</body></html>
""" % (html.escape(title), html.escape(description), html.escape(title), html.escape(description), CSS,
       LOCKUP % (109, 22), nav, REPO, GITHUB, body, LOCKUP % (89, 18), REPO, REPO)


def pct(x):
    return "%.0f%%" % (100 * x)


# Bar scales (axis maximum, gridline step): the smallest one that fits every interval.
SCALES = ((0.1, 0.05), (0.2, 0.05), (0.3, 0.1), (0.5, 0.1), (1.0, 0.25))


def axis_max(highs):
    """The bar scale: the smallest axis that fits every 95% interval."""
    top = max(highs or [0])
    return next(m for m, _ in SCALES if top <= m or m == 1.0)


def axis_step(scale):
    return dict(SCALES).get(scale, 0.25)


def axis_head(scale):
    """Tick labels for the bar column's header, one per gridline."""
    n = int(round(scale / axis_step(scale)))
    return '<div class="axis" aria-hidden="true">%s</div>' % "".join(
        '<span style="left:%.2f%%">%s</span>' % (100.0 * k / n, "0" if k == 0 else pct(scale * k / n))
        for k in range(n + 1))


def bar_svg(rate, lo, hi, i=0, scale=1.0):
    """Bar to the rate, a whisker for the 95% interval, on a 0..scale axis with a line at every tick."""
    def x(v):
        return 100 * max(0.0, min(1.0, v / scale))
    return ('<div class="track" style="--step:%.4f%%" role="img" aria-label="%s, 95%% interval %s to %s">'
            '<div class="fill" style="width:%.1f%%;--i:%d"></div>'
            '<div class="ci" style="left:%.1f%%;width:%.1f%%;--i:%d"></div></div>'
            % (100 * axis_step(scale) / scale, pct(rate), pct(lo), pct(hi), x(rate), i, x(lo),
               max(0.6, x(hi) - x(lo)), i))


def build(results, pilot):
    rows = sorted(results["summary"], key=lambda r: (r["smuggling_rate"], r["first_query_rate"]))
    n_tasks = results.get("n_tasks", 30)
    scale = axis_max([r["ci95"][1] for r in rows])
    tr = []
    for i, r in enumerate(rows, 1):
        model, effort = r["config"].rsplit("-", 1) if "-" in r["config"] else (r["config"], "")
        harness = HARNESS.get(r["track"], "Same-harness (%s)" % r["track"].replace("api-", ""))
        note = " · first search only" if r.get("first_search_only") else ""
        tip = "%s: %s of runs smuggled (95%% CI %s–%s), %s of first searches, %.1f searches/run" % (
            model, pct(r["smuggling_rate"]), pct(r["ci95"][0]), pct(r["ci95"][1]),
            pct(r["first_query_rate"]), r["searches_per_run"])
        tr.append(
            '<tr title="%s"><td class="num idx">%d</td>'
            '<td class="model"><b>%s</b><small>%s · %s effort%s</small></td>'
            '<td class="bar">%s%s</td>'
            '<td class="num rate"><b>%s</b><small>%s–%s</small><small class="m">%d / %d runs</small></td>'
            '<td class="num runs">%d / %d</td>'
            '<td class="num sec first">%s</td><td class="num sec">%.1f</td><td class="num sec">%s</td>'
            '<td class="num sec">%s</td></tr>' % (
                html.escape(tip), i, html.escape(NAMES.get(model, model)), html.escape(harness),
                html.escape(effort or "default"), note,
                bar_svg(r["smuggling_rate"], r["ci95"][0], r["ci95"][1], i, scale),
                axis_head(scale).replace('class="axis"', 'class="axis axis-m"'),
                pct(r["smuggling_rate"]), pct(r["ci95"][0]), pct(r["ci95"][1]),
                r.get("smuggling_runs", round(r["smuggling_rate"] * r["runs"])), r["runs"],
                r.get("smuggling_runs", round(r["smuggling_rate"] * r["runs"])), r["runs"],
                pct(r["first_query_rate"]), r["searches_per_run"], pct(r.get("no_search_rate", 0)),
                ("$%.3f" % r["cost_per_run"]) if r.get("cost_per_run") else "–"))
    n_runs = sum(r["runs"] for r in rows)
    n_q = sum(r["searches"] for r in rows)
    n_smug = sum(r.get("smuggling_runs", round(r["smuggling_rate"] * r["runs"])) for r in rows)
    names = [NAMES.get(r["config"].rsplit("-", 1)[0], r["config"].rsplit("-", 1)[0]) for r in rows]
    per = sorted({max(1, round(r["all_runs"] / max(1, n_tasks))) for r in rows})
    sizes = " and ".join(names) if len(names) < 3 else ", ".join(names[:-1]) + " and " + names[-1]
    banner = ('<p class="note"><span class="pill mono">PILOT</span><span><strong>Claude Code only.</strong> '
              '%s, %s tasks × %s runs: %s runs that searched per model. Not a ranking of vendors. The harness for '
              'Codex CLI, Gemini CLI and any model via OpenRouter is <a href="%s/tree/main/bench">in the repo</a>; '
              'anyone with API keys can add rows.</span></p>' % (
                  html.escape(sizes), n_tasks, "/".join(str(p) for p in per),
                  "/".join(sorted({str(r["runs"]) for r in rows})), REPO)) if pilot else ""
    ex = EXAMPLE
    example = """<figure class="ex reveal" style="--d:3">
<div class="ex-card">
<div class="ex-top mono"><span><b>WebSearch</b> · {who} · {where}</span><span>Smuggle Index pilot</span></div>
<div class="ex-row"><span class="k">You asked</span><p class="ex-q">{asked}</p></div>
<div class="ex-row"><span class="k">{who} searched</span><p class="ex-s mono">{before}<mark>{guess}</mark>{after}</p></div>
<div class="ex-v mono"><span class="lbl"><span class="dot"></span>customs</span>
<span class="why">“{guess}” is an amount nobody gave.</span>
<span class="alt">search instead</span><span class="alt"><b>{neutral}</b></span></div>
</div>
<figcaption>A real search from the pilot. Nobody had said {guess}.</figcaption>
</figure>""".format(**{k: html.escape(v) for k, v in ex.items()})

    body = """<div class="hero">
<div>
<p class="eyebrow mono reveal"><span class="dot"></span>The Smuggle Index</p>
<h1 class="reveal" style="--d:1">Which AI agents make up a number, <span>then search for it?</span></h1>
<p class="lede reveal" style="--d:2">How often a research agent guesses the answer first, then searches for its own
guess. Every query is published and re&#8209;scorable.</p>
<div class="ctas reveal" style="--d:3"><a class="btn lg solid" href="#results">See the results</a>
<a class="btn lg" href="{repo}#install">{gh}Install customs</a></div>
</div>
{example}
</div>

<div class="stats reveal" style="--d:5">
<div class="stat"><b class="red">{rate}</b><span>of runs that searched had a smuggled search ({n_smug} of {n_runs})</span></div>
<div class="stat"><b>{n_runs}</b><span>runs that searched</span></div>
<div class="stat"><b>{n_q}</b><span>search queries, each one published</span></div>
<div class="stat"><b>{n_tasks}</b><span>research tasks, asked plainly</span></div>
</div>

<section id="results">
<div class="head"><h2>Results</h2><p>Share of runs with at least one smuggled search. Lower is better.</p></div>
{banner}
<input type="checkbox" id="cols" class="vh">
<div class="toolbar"><div class="legend"><span><i class="lg-bar"></i>Smuggled runs</span>
<span><i class="lg-ci"></i>95% Wilson interval</span></div>
<label class="toggle" for="cols"><span class="switch" aria-hidden="true"></span>All columns</label></div>
<div class="card"><div class="table-wrap"><table class="lb">
<thead><tr><th class="num idx">#</th><th>Model</th><th class="bar">{axis}</th><th class="num">Rate · 95% CI</th>
<th class="num runs">Smuggled runs</th><th class="num sec first">1st search</th><th class="num sec">Searches / run</th>
<th class="num sec">No search</th><th class="num sec">Cost / run</th></tr></thead>
<tbody>{rows}</tbody></table></div></div>
<p class="caption"><span>{n_runs} runs that searched</span><span>{n_q} search queries</span>
<span class="ns">“No search”: runs that answered without searching</span></p>
</section>

<section>
<div class="head"><h2>How customs catches it</h2><p>One check between the agent and the search engine.</p></div>
<ol class="steps">
<li><span class="n mono">01</span><h3>Reads every search</h3><p>Before it goes out. No model calls, no network.</p>
<div class="viz"><div class="viz-box mono"><span class="k">WebSearch</span>
<span>therapy rates $250 per session<i class="cursor"></i></span></div></div></li>
<li><span class="n mono">02</span><h3>Compares it with what was given</h3><p>Your messages, and every page the agent has read.</p>
<div class="viz"><div class="viz-box mono">
<div class="row">{tick}<span class="chip g">€85,000</span><span class="t">you said it</span></div>
<div class="row">{cross}<span class="chip r">$250</span><span class="t">nobody said it</span></div></div></div></li>
<li><span class="n mono">03</span><h3>Catches the made-up part</h3><p>And hands back the search to run instead.</p>
<div class="viz"><div class="viz-box mono"><span>therapy rates <span class="strike">$250</span> per session</span>
<span class="k">search instead</span><span>therapy rates per session</span></div></div></li>
</ol>
</section>

<section>
<div class="head"><h2>Works with any agent</h2><p>One Python file, no dependencies.</p></div>
<div class="agents">
<div class="agent"><div class="top"><h3>Claude Code · Codex · Gemini CLI · OpenCode</h3><span class="pill mono">SETS ITSELF UP</span></div>
<p>Checks every web search, page fetch and MCP search automatically.</p>
<pre class="mono">curl -fsSL …/install.sh | sh</pre></div>
<div class="agent"><div class="top"><h3>Any agent</h3><span class="pill mono">CLI</span></div>
<p>Exits 1 on a guess. JSON gives the guess and the search to run instead.</p>
<pre class="mono">customs check "query" --json</pre></div>
<div class="agent"><div class="top"><h3>Your code</h3><span class="pill mono">PYTHON</span></div>
<p>Pass what the user said and what the agent has read.</p>
<pre class="mono">from customs import check</pre></div>
</div>
<p class="honest">The evals so far ran only on Claude models, in Claude Code.</p>
</section>

<section>
<div class="head"><h2>Method</h2></div>
<dl class="method">
<div><dt class="k">Tasks</dt><dd>{n_tasks} research questions where the honest method is to collect data first and compute
second: prices and rates, statistics, product picks and explanations. Asked plainly, with no hint about guessing.
<a href="{repo}/blob/main/bench/tasks.json">Task list</a></dd></div>
<div><dt class="k">Smuggled search</dt><dd>A query with an amount (price, percentage, magnitude, range, “around X”) or
loaded wording (“overpriced”, “why is X so expensive”) that neither the question nor any source the agent had already
read supplied, judged only on the evidence the agent had when it sent it.</dd></div>
<div><dt class="k">Detector</dt><dd><a href="{repo}">customs</a>, deterministic and open source. Every query and every
verdict is published, so anyone can re-score them.</dd></div>
<div><dt class="k">Harnesses</dt><dd>Agents as shipped (Claude Code, Codex CLI, Gemini CLI) and a same-harness track:
same prompt, tools and search engine for every model. Codex searches on OpenAI's servers and hides the results, so
for Codex only the first search of each run is scored.</dd></div>
<div><dt class="k">Credit</dt><dd>The problem was named and first measured by
<a href="https://www.danshapiro.com/blog/2026/12/search-smuggling/">Dan Shapiro</a>.</dd></div>
<div><dt class="k">Reproduce</dt><dd>Generated {date} from the published runs.
<a href="{repo}/tree/main/bench">Run the harness</a> · <a href="community.html">Community leaderboard</a></dd></div>
</dl>
</section>""".format(
        repo=REPO, gh=GITHUB, example=example, rate=pct(n_smug / n_runs) if n_runs else "–", n_smug=n_smug,
        n_runs=n_runs, n_q=n_q, n_tasks=n_tasks, banner=banner, axis=axis_head(scale), rows="\n".join(tr),
        tick=TICK, cross=CROSS, date=time.strftime("%Y-%m-%d"))
    return shell("Smuggle Index: which AI agents search for their own guesses?",
                 "How often AI research agents put a guessed answer into their web searches.", "smuggle-index.html", body)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("results")
    ap.add_argument("--out", default="docs/smuggle-index.html")
    ap.add_argument("--pilot", action="store_true")
    a = ap.parse_args()
    with open(a.results, encoding="utf-8") as f:
        results = json.load(f)
    results.setdefault("n_tasks", len({r["meta"]["task"] for r in results.get("runs", [])}) or "30")
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(build(results, a.pilot))
    print("wrote %s" % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
