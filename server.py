import io, json, os, re, sqlite3, threading, webbrowser, zipfile
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get('WRITING_DB', str(ROOT / 'writing.sqlite3')))
PORT = int(os.environ.get('WRITING_PORT', '4318'))
SECTIONS = ['主线 · 全文', '支线 · 细纲', '支线 · 人物设定', '支线 · 人物小传', '支线 · 世界观']
TEMPLATES = [
 ('送到', '一个人答应把一件东西送到某人手里，途中遇到阻碍，最后决定是否兑现承诺，并承担结果。', ['接下递送任务，写清不能随便放弃的理由。', '途中遇到一个阻碍，尝试解决并付出代价。', '发现新信息，继续与放弃各有代价。', '作出选择，写清东西的去向和人物的处境。']),
 ('找回', '一个人丢失了一样重要的东西，寻找之后，决定是否把它带回。', ['发现失去，开始寻找。', '得到线索，但寻找受到阻碍。', '找到东西，发现它已改变或另有归属。', '决定带回或留下，接受结果。']),
 ('回家', '一个离家的人想回去，途中遇到阻碍，最后抵达或决定留下。', ['发生一件事，让主角决定回家。', '返回途中遇到阻碍。', '发现家或自己已经改变。', '决定自己的归处，并采取行动。']),
 ('守约', '两个人约定做一件事，其中一人无法赴约，另一人必须作出选择。', ['建立一个具体约定。', '约定临近，一人缺席。', '得知缺席的原因，原计划难以继续。', '完成、改变或终止约定，写出后果。']),
 ('借来的东西', '一个人借到一样东西，用它解决困难，最后必须归还。', ['遇到困难，借来一样东西。', '使用它，暂时解决问题。', '归还期限到了，但主角还需要它。', '归还或违约，承担代价。']),
 ('一顿饭', '一个人想和另一个人吃一顿饭，准备过程中发生冲突，最后饭局有了结果。', ['提出邀请，写清目的。', '为饭局准备，遇到一个阻碍。', '双方真正的心事暴露。', '吃完、散场或拒绝赴宴，关系出现变化。']),
 ('说出真相', '一个人藏着一个秘密，事件迫使他决定是否说出来。', ['建立秘密和隐瞒的理由。', '一件事让秘密难以继续隐藏。', '看清说出与不说的代价。', '作出决定，写出受到影响的人如何反应。']),
 ('最后一次尝试', '一个人想完成一件小事，失败后得到最后一次机会。', ['提出具体目标。', '尝试失败，失去一些东西。', '最后一次机会到来，必须改变做法。', '成功或失败，事情落定。'])]

TEMPLATES.extend([
 ('挣脱', '一个受人控制的人成功反抗，却最终败于对方留下的力量。', ['起：主角拥有一个看似重要的身份，实际必须听命于另一个人。', '承：一件事让主角决定反抗，开始秘密准备。', '转：主角成功除掉控制者，却发现对方留下的人或规则仍在运作。', '合：主角作最后一次抵抗，最终失败，写出他的下场。']),
 ('不要回头', '一个人获得挽回失去之物的机会，却在最后关头违反条件，彻底失去它。', ['起：主角失去一个人或一样东西，想要挽回。', '承：主角争取到一次机会，但必须遵守一个条件。', '转：接近成功时，怀疑、恐惧或冲动使主角违反条件。', '合：机会失效，主角带着最终的失去离开。']),
 ('认错人', '一个人把陌生人认成自己等待的人，双方因此做成了一件事，最后才发现认错了。', ['起：主角等一个人，误把来者当成对方。', '承：两人一起处理一件具体的事。', '转：身份揭穿，但事情已经做到一半。', '合：两人决定完成或终止，写出分别时的结果。']),
 ('愿望照办', '一个人的愿望被准确实现，却带来了他没有想到的后果。', ['起：主角提出一个明确愿望。', '承：愿望实现，主角获得好处。', '转：愿望附带的后果开始影响生活。', '合：主角付出代价撤销愿望，或者接受它，生活落定。']),
 ('敌人帮了我', '一个人陷入困境，唯一愿意帮忙的是自己的敌人。', ['起：主角遇到一个独自解决不了的困难。', '承：敌人提出帮助，并附带一个条件。', '转：主角必须决定是否兑现条件，即使敌人已经帮完了。', '合：主角兑现或违约，双方关系因此改变。']),
 ('藏起来的好东西', '一个人得到一样好东西，想独自留下，却不得不决定是否拿出来。', ['起：主角意外得到某样东西，秘密藏好。', '承：主角享用它，同时掩饰它的存在。', '转：另一个人急需它，主角面临选择。', '合：主角分享或继续隐瞒，写出东西和双方的最终处境。']),
 ('预言错了', '一个人相信某件事必将发生，为此作了准备，结果等来的却是另一件事。', ['起：主角得到一个预言或可靠消息。', '承：主角围绕它安排生活，付出代价。', '转：事情没有如期发生，准备反而制造了麻烦。', '合：主角处理自己造成的后果，决定如何面对往后的生活。']),
 ('轮到我了', '一个人一直旁观别人承担某种责任，直到这次轮到自己。', ['起：主角看着别人履行一项职责，觉得自己不会如此。', '承：原来的人缺席，职责落到主角身上。', '转：主角遇到自己曾经轻视的难处。', '合：主角以自己的方式完成或拒绝，承担结果。'])
])

# Append to preserve existing projects template IDs.
TEMPLATES.extend([('突然拥有', '一个人突然获得一种能力，用它改变处境，却引发了意料之外的麻烦。', ['起：主角意外获得一种能力，发现它能改变眼前的处境。', '承：主角尝试使用能力，获得好处。', '转：能力引发意外后果，原来的办法无法解决。', '合：主角决定如何面对能力与后果，事情有了结果。']), ('再来一次', '一个人获得重来一段经历的机会，试图改变结果，却发现必须改变自己的选择。', ['起：主角经历一个不愿接受的结果，获得重来的机会。', '承：主角重新经历这段过程，尝试改变结果。', '转：主角发现原来的选择仍会带来同样的困境。', '合：主角作出新的选择，接受最终结果，重来结束。']), ('只剩一次', '一个人获得只能使用三次的能力，用掉两次后，必须决定最后一次留给谁。', ['起：得到一种只能使用三次的能力。', '承：用掉两次，改善自己的处境。', '转：另一个人陷入困境，救他会耗掉最后一次机会。', '合：选择使用或保留，写清两人的最终处境。']), ('能力有代价', '一个人获得强大的能力，越使用越失去重要的东西，最后决定是否再用一次。', ['起：意外得到能力，解决眼前困难。', '承：继续使用，发现每次都会付出同一种代价。', '转：更大的困难出现，再用一次就会失去最珍惜的东西。', '合：使用能力或另找办法，事情结束，代价落定。']), ('身体借我一天', '两个人突然交换身体，必须替对方应付一件重要的事，才能换回来。', ['起：两个不理解彼此的人交换了身体。', '承：约定替对方完成当天的一件重要事情。', '转：亲身遇到对方的困难，原来的办法行不通。', '合：合作完成事情，换回身体，关系有了变化。']), ('被选中的普通人', '一个普通人被误认为英雄，身份揭穿后，用自己的普通本领解决危机。', ['起：被认作英雄，接下一个自己做不到的任务。', '承：尝试装作有能力，事情越来越糟。', '转：身份暴露，却发现自己的普通本领恰好有用。', '合：用这个本领解决眼前危机，决定留下或离开。']), ('另一个我来了', '另一个世界的自己突然出现，帮忙改变人生，却想取代自己。', ['起：另一个自己出现，提出解决一个难题。', '承：接受帮助，生活暂时变好。', '转：对方开始占据主角的关系与身份，拒绝离开。', '合：守住或放弃自己的生活，两个自己的去向落定。']), ('倒计时开始', '一个人突然看见灾难的倒计时，没人相信他，他必须在时间耗尽前救下一个人。', ['起：看见一个只有自己能看见的倒计时。', '承：警告无人相信，独自寻找灾难发生的位置。', '转：找到位置，但时间只够救一个具体的人。', '合：采取行动，倒计时归零，写清救援的结果。'])])

def now(): return datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(timespec='seconds')
def count(s): return len(re.findall(r'[^\s]', s))
def connect():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c
def init():
    with connect() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY, title TEXT, template INTEGER, created TEXT);
        CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY, project INTEGER, section TEXT, title TEXT, body TEXT, updated TEXT);
        CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY, entry INTEGER, body TEXT, created TEXT);
        CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY, project INTEGER, day TEXT, added INTEGER);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);''')
        if 'deleted' not in [r['name'] for r in c.execute('PRAGMA table_info(projects)')]:
            c.execute('ALTER TABLE projects ADD COLUMN deleted TEXT')
        if 'deleted' not in [r['name'] for r in c.execute('PRAGMA table_info(entries)')]:
            c.execute('ALTER TABLE entries ADD COLUMN deleted TEXT')
        if 'template_locked' not in [r['name'] for r in c.execute('PRAGMA table_info(projects)')]:
            c.execute('ALTER TABLE projects ADD COLUMN template_locked INTEGER DEFAULT 0')
        if 'template_id' not in [r['name'] for r in c.execute('PRAGMA table_info(entries)')]:
            c.execute('ALTER TABLE entries ADD COLUMN template_id INTEGER')
            for i,t in enumerate(TEMPLATES):
                c.execute('UPDATE entries SET template_id=? WHERE title=? AND section=?',(i,'故事骨架 · '+t[0],SECTIONS[1]))
        for p in c.execute('SELECT id FROM projects').fetchall():
            active=c.execute('SELECT id FROM entries WHERE project=? AND template_id IS NOT NULL AND deleted IS NULL ORDER BY id DESC',(p['id'],)).fetchall()
            if active:
                chosen=c.execute('SELECT template_id FROM entries WHERE id=?',(active[0]['id'],)).fetchone()[0]
                c.execute('UPDATE projects SET template=?,template_locked=1 WHERE id=?',(chosen,p['id']))
            for old in active[1:]: c.execute('UPDATE entries SET deleted=? WHERE id=?',(now(),old['id']))
        if not c.execute('SELECT 1 FROM projects').fetchone():
            c.execute('INSERT INTO projects(title,template,created) VALUES(?,?,?)', ('我的第一部完整故事', 0, now()))
        c.execute('INSERT OR IGNORE INTO settings VALUES(?,?)', ('enabled','true'))
        c.execute('INSERT OR IGNORE INTO settings VALUES(?,?)', ('reminder','20:30'))

def state():
    with connect() as c:
        return dict(project_trash=[dict(x) for x in c.execute('SELECT * FROM projects WHERE deleted IS NOT NULL')], projects=[dict(x) for x in c.execute('SELECT * FROM projects WHERE deleted IS NULL')], entries=[dict(x) for x in c.execute('SELECT * FROM entries WHERE deleted IS NULL ORDER BY id')], trash=[dict(x) for x in c.execute('SELECT * FROM entries WHERE deleted IS NOT NULL ORDER BY deleted DESC')], activity=[dict(x) for x in c.execute('SELECT project,day,SUM(added) AS added FROM activity GROUP BY project,day')], settings={x['key']: x['value'] for x in c.execute('SELECT * FROM settings')}, templates=[dict(title=t[0], premise=t[1], steps=t[2]) for t in TEMPLATES], sections=SECTIONS, today=now()[:10])

def docx(project):
    s = state(); p = next(x for x in s['projects'] if x['id'] == project)
    paragraphs = [p['title'], '完成大于完美 · 正文有结尾，故事有结果']
    for section in SECTIONS:
        paragraphs.append(section)
        for e in s['entries']:
            if e['project'] == project and e['section'] == section:
                paragraphs.append(e['title']); paragraphs.extend(e['body'].splitlines())
    xml = '<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + ''.join('<w:p><w:r><w:t xml:space="preserve">'+escape(t)+'</w:t></w:r></w:p>' for t in paragraphs) + '<w:sectPr/></w:body></w:document>'
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr('_rels/.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr('word/document.xml', xml)
    return b.getvalue()

class Handler(BaseHTTPRequestHandler):
    def send(self, data, kind='application/json; charset=utf-8', status=200, filename=None):
        if not isinstance(data, bytes): data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(data)))
        if filename: self.send_header('Content-Disposition', 'attachment; filename="'+filename+'"')
        self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        from urllib.parse import urlparse, parse_qs
        u = urlparse(self.path); q = parse_qs(u.query)
        try:
            if u.path == '/api/state': self.send(state())
            elif u.path == '/api/history':
                with connect() as c: self.send([dict(x) for x in c.execute('SELECT * FROM revisions WHERE entry=? ORDER BY id DESC', (int(q['id'][0]),))])
            elif u.path == '/api/export': self.send(docx(int(q['project'][0])), 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', filename='story.docx')
            elif u.path == '/api/backup':
                with connect() as c:
                    self.send({t:[dict(x) for x in c.execute('SELECT * FROM '+t)] for t in ['projects','entries','revisions','activity','settings']}, filename='writing-backup.json')
            elif u.path == '/': self.send((ROOT/'index.html').read_bytes(), 'text/html; charset=utf-8')
            else: self.send({'error':'不存在'}, status=404)
        except Exception as e: self.send({'error':str(e)}, status=400)
    def do_POST(self):
        if self.headers.get('Origin') not in (None, f'http://127.0.0.1:{PORT}', f'http://localhost:{PORT}'):
            return self.send({'error':'来源不允许'}, status=403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n > 10000000: raise ValueError('内容太大')
            d=json.loads(self.rfile.read(n))
            with connect() as c:
                if self.path in ('/api/save', '/api/template-outline'):
                    template_insert=self.path == '/api/template-outline'
                    if template_insert:
                        p=c.execute('SELECT template,template_locked FROM projects WHERE id=?',(int(d['project']),)).fetchone()
                        if not p: raise ValueError('故事不存在')
                        if p['template_locked']: raise ValueError('故事模板已锁定，不能更改')
                        template=int(d.get('template',p['template']))
                        if not 0<=template<len(TEMPLATES): raise ValueError('模板不存在')
                        t=TEMPLATES[template]
                        c.execute('UPDATE entries SET deleted=? WHERE project=? AND template_id IS NOT NULL AND deleted IS NULL',(now(),int(d['project'])))
                        c.execute('UPDATE projects SET template=?,template_locked=1 WHERE id=?',(template,int(d['project'])))
                        d=dict(project=d['project'],section=SECTIONS[1],title='故事骨架 · '+t[0],body='极简情节：'+t[1]+'\n\n'+'\n'.join(str(i+1)+'. '+s for i,s in enumerate(t[2])))
                    pid=int(d['project']); section=d['section']; title=str(d['title']).strip() or '未命名片段'; body=str(d['body'])
                    if section not in SECTIONS or not c.execute('SELECT 1 FROM projects WHERE id=?',(pid,)).fetchone(): raise ValueError('分区或项目无效')
                    old=c.execute('SELECT * FROM entries WHERE id=? AND project=? AND deleted IS NULL',(d.get('id'),pid)).fetchone()
                    if d.get('id') and not old: raise ValueError('片段不存在')
                    # Only increases beyond the historical maximum count toward the daily target.
                    maximum=max([count(old['body']) if old else 0]+[count(x['body']) for x in c.execute('SELECT body FROM revisions WHERE entry=?',(d.get('id'),))])
                    added=0 if template_insert else max(0,count(body)-maximum)
                    if old:
                        if old['body'] != body: c.execute('INSERT INTO revisions(entry,body,created) VALUES(?,?,?)',(old['id'],old['body'],old['updated']))
                        eid=old['id']; c.execute('UPDATE entries SET section=?,title=?,body=?,updated=? WHERE id=?',(section,title,body,now(),eid))
                    else: eid=c.execute('INSERT INTO entries(project,section,title,body,updated) VALUES(?,?,?,?,?)',(pid,section,title,body,now())).lastrowid
                    if template_insert: c.execute('UPDATE entries SET template_id=? WHERE id=?',(template,eid))
                    c.execute('INSERT INTO activity(project,day,added) VALUES(?,?,?)',(pid,now()[:10],added))
                    result={'id':eid,'added':added}
                elif self.path in ('/api/delete-project','/api/restore-project'):
                    r=c.execute('UPDATE projects SET deleted=? WHERE id=?',(now() if self.path=='/api/delete-project' else None,int(d['project'])))
                    if not r.rowcount: raise ValueError('故事不存在')
                    result={'ok':True}
                elif self.path in ('/api/delete-entry','/api/restore-entry'):
                    if self.path=='/api/restore-entry':
                        target=c.execute('SELECT template_id FROM entries WHERE id=? AND project=?',(int(d['id']),int(d['project']))).fetchone()
                        if target and target['template_id'] is not None:
                            p=c.execute('SELECT template,template_locked FROM projects WHERE id=?',(int(d['project']),)).fetchone()
                            if p['template_locked'] and p['template']!=target['template_id']: raise ValueError('故事模板已锁定，不能恢复其他模板')
                            c.execute('UPDATE entries SET deleted=? WHERE project=? AND template_id IS NOT NULL AND deleted IS NULL AND id!=?',(now(),int(d['project']),int(d['id'])))
                    r=c.execute('UPDATE entries SET deleted=? WHERE id=? AND project=?',(now() if self.path=='/api/delete-entry' else None,int(d['id']),int(d['project'])))
                    if not r.rowcount: raise ValueError('片段不存在')
                    result={'ok':True}
                elif self.path == '/api/project':
                    title=str(d.get('title','')).strip()
                    template=d.get('template')
                    if template is not None:
                        template=int(template)
                        if not 0<=template<len(TEMPLATES): raise ValueError('模板不存在')
                    title=title or (TEMPLATES[template][0] if template is not None else '未命名故事')
                    if len(title)>200: raise ValueError('故事名称最多200字')
                    pid=c.execute('INSERT INTO projects(title,template,created,template_locked) VALUES(?,?,?,1)',(title,template,now())).lastrowid
                    if template is not None:
                        t=TEMPLATES[template]
                        c.execute('INSERT INTO entries(project,section,title,body,updated,template_id) VALUES(?,?,?,?,?,?)',(pid,SECTIONS[1],'故事骨架 · '+t[0],'极简情节：'+t[1]+'\n\n'+'\n'.join(str(i+1)+'. '+step for i,step in enumerate(t[2])),now(),template))
                    result={'id':pid}
                elif self.path == '/api/rename':
                    title=str(d['title']).strip()
                    if not title: raise ValueError('故事名称不能为空')
                    if len(title)>200: raise ValueError('故事名称最多200字')
                    updated=c.execute('UPDATE projects SET title=? WHERE id=?',(title,int(d['project'])))
                    if not updated.rowcount: raise ValueError('故事不存在')
                    result={'ok':True}
                elif self.path == '/api/settings':
                    for k,v in d.items(): c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(k,str(v)))
                    result={'ok':True}
                elif self.path == '/api/restore':
                    if c.execute('SELECT 1 FROM entries').fetchone(): raise ValueError('恢复仅支持空资料库，请先导出备份并使用新的资料库文件启动，避免覆盖现有写作。')
                    columns={'projects':['id','title','template','created'],'entries':['id','project','section','title','body','updated'],'revisions':['id','entry','body','created'],'activity':['id','project','day','added'],'settings':['key','value']}
                    for table,cols in columns.items():
                        rows=d[table]; c.execute('DELETE FROM '+table)
                        for row in rows:
                            actual=cols+(['deleted'] if table in ('entries','projects') else [])+(['template_id'] if table=='entries' else [])+(['template_locked'] if table=='projects' else [])
                            c.execute('INSERT INTO '+table+'('+','.join(actual)+') VALUES('+','.join('?' for _ in actual)+')',[row.get(k) for k in actual])
                    result={'ok':True}
                else: raise ValueError('未知操作')
            self.send(result)
        except Exception as e: self.send({'error':str(e)}, status=400)

if __name__ == '__main__':
    init()
    server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
    print(f'写完助手：http://127.0.0.1:{PORT}',flush=True)
    if '--open' in __import__('sys').argv: threading.Timer(0.5,lambda:webbrowser.open(f'http://127.0.0.1:{PORT}')).start()
    server.serve_forever()
