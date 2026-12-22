"""Self-contained interactive HTML report for aggregate tables."""
import json
from pathlib import Path


def render(title, tables, path):
    payload = json.dumps(tables, ensure_ascii=True).replace('<', '\\u003c')
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Analytics report</title><style>
body{font:15px system-ui;background:#f0f4f8;color:#172c40;margin:0}
main{max-width:1100px;margin:auto;padding:24px}section{background:white;border-radius:12px;padding:20px;margin:16px 0;box-shadow:0 2px 8px #18364b16}
table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:9px;border-bottom:1px solid #dce4eb}
button,select{font:inherit;padding:7px;border:1px solid #aabac8;border-radius:6px;background:white}
.bar{height:14px;background:#dce8ef;border-radius:4px;margin:4px 0 10px}.fill{height:100%;background:#087e8b;border-radius:4px}
.scroll{overflow:auto}small{color:#4b657b}</style>
<main><small>ANALYST CASE STUDY</small><h1>TITLE</h1><div id="report"></div></main>
<script>
const tables=PAYLOAD, root=document.getElementById('report');
function el(tag,s){let e=document.createElement(tag);if(s!==undefined)e.textContent=s;return e}
for(const [name,rows] of Object.entries(tables)){
 if(!rows.length)continue;
 let sec=el('section');sec.append(el('h2',name.replaceAll('_',' ')));
 let cols=Object.keys(rows[0]), label=cols.find(k=>typeof rows[0][k]==='string')||cols[0];
 let nums=cols.filter(k=>typeof rows[0][k]==='number');
 let select=el('select');for(const k of nums){let o=el('option',k);o.value=k;select.append(o)}
 let chart=el('div');function draw(){chart.replaceChildren();let k=select.value;if(!k)return;
 let max=Math.max(1,...rows.map(r=>Math.abs(r[k]||0)));
 for(const r of rows.slice(0,50)){chart.append(el('div',r[label]+' · '+r[k]));let bar=el('div');bar.className='bar';let fill=el('div');fill.className='fill';fill.style.width=100*Math.abs(r[k]||0)/max+'%';bar.append(fill);chart.append(bar)}}
 if(nums.length){sec.append(el('span','Chart measure '),select,chart);select.onchange=draw;draw()}
 let wrap=el('div');wrap.className='scroll';let t=el('table'),head=el('tr');for(const c of cols)head.append(el('th',c));t.append(head);
 for(const r of rows){let tr=el('tr');for(const c of cols)tr.append(el('td',r[c]??''));t.append(tr)}
 wrap.append(t);sec.append(wrap);root.append(sec)
}
</script></html>"""
    import html
    Path(path).write_text(page.replace('TITLE', html.escape(title)).replace('PAYLOAD', payload), encoding='utf-8')
