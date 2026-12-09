"""Generate a public static edition from source code only; never read writing.sqlite3."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs'

def build():
    OUT.mkdir(exist_ok=True)
    catalog = dict(templates=[dict(title=t[0],premise=t[1],steps=t[2]) for t in server.TEMPLATES], sections=server.SECTIONS)
    (OUT/'catalog.js').write_text('globalThis.WRITING_CATALOG='+json.dumps(catalog,ensure_ascii=False)+';\n')
    for name in ['browser-store.js','browser-downloads.js']:
        (OUT/name).write_bytes((ROOT/'web'/name).read_bytes())
    html=(ROOT/'index.html').read_text()
    html=html.replace('<script>', '<script src="catalog.js"></script><script src="browser-store.js"></script><script src="browser-downloads.js"></script><script>',1)
    start=html.index('async function api(');end=html.index('\nfunction toast',start)
    html=html[:start]+"const browserStore=WritingBrowser.createStore(localStorage,WRITING_CATALOG);\nasync function api(path,data){return browserStore.api(path,data)}"+html[end:]
    # All navigation stays under /repository/ on project Pages, including reloads.
    html=html.replace('/?page=', './?page=').replace('href="/"','href="./"').replace("?'/'", "?'./'")
    html=html.replace("location.href='/api/export?project='+P", "exportBrowserWord().catch(e=>toast(e.message))")
    html=html.replace("location.href='/api/backup'", "api('backup').then(db=>download(JSON.stringify(db,null,2),'writing-backup.json')).catch(e=>toast(e.message))")
    # Isolate selections/themes from the local Python edition and from other Pages apps.
    for key in ['writing-project','writing-theme','writing-reminded']:
        html=html.replace(key, 'writing-pages:'+"'+location.pathname.replace(/[^/]*$/,"")+'"+':'+key)
    html=html.replace('正文、历史版本和每日进度都存在本机。定期下载一份完整备份。','网页版的正文、历史和打卡保存在当前浏览器。清理网站数据会删除它们；请定期下载完整备份。可通过 JSON 备份与本地版迁移。')
    html=html.replace('<title>写完 · 从零开始的故事</title>','<title>写完 · 在线写作桌</title><meta name="description" content="完成大于完美。用极简故事模版开始，每天写300字，把一个故事写完。">')
    html=html.replace('<div class="welcome"><div class="brand">','<div class="welcome"><div class="brand">')
    html=html.replace('完成大于完美。每天一点，把故事写到结尾。</p>', '完成大于完美。每天一点，把故事写到结尾。</p><p class="muted">在线体验 · 内容保存在当前浏览器，可导出备份。</p>')
    (OUT/'index.html').write_text(html)
    (OUT/'.nojekyll').touch()
    print('Generated docs/ from source, with '+str(len(catalog['templates']))+' templates; no private data included.')
if __name__=='__main__': build()
