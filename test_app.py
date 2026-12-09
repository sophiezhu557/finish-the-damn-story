import io, json, tempfile, unittest, zipfile
from pathlib import Path
import server

class WritingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.previous = server.DB
        server.DB = Path(self.tmp.name) / 'test.sqlite3'
        server.init()
    def tearDown(self):
        server.DB = self.previous
        self.tmp.cleanup()
    def post(self, path, data):
        raw = json.dumps(data).encode()
        h = server.Handler.__new__(server.Handler)
        h.path = '/api/' + path
        h.headers = {'Content-Length': str(len(raw))}
        h.rfile = io.BytesIO(raw)
        result = []
        h.send = lambda data, **kw: result.append((data, kw.get('status', 200)))
        h.do_POST()
        return result[0]
    def test_progress_history_and_export(self):
        entry = dict(project=1, section=server.SECTIONS[0], title='启程', body='字'*300)
        r,status = self.post('save', entry)
        self.assertEqual(status,200)
        self.assertEqual(r['added'],300)
        entry['id'] = r['id']
        entry['body'] = '字'*100
        self.assertEqual(self.post('save',entry)[0]['added'],0)
        entry['body'] = '字'*310
        self.assertEqual(self.post('save',entry)[0]['added'],10)
        entry['section'] = server.SECTIONS[3]
        self.assertEqual(self.post('save',entry)[0]['added'],0)
        self.assertEqual(server.state()['activity'][0]['added'],310)
        with server.connect() as c:
            self.assertEqual(c.execute('SELECT count(*) FROM revisions').fetchone()[0],2)
        with zipfile.ZipFile(io.BytesIO(server.docx(1))) as z:
            from xml.etree import ElementTree
            xml=z.read('word/document.xml')
            ElementTree.fromstring(xml)
            self.assertIn('启程',xml.decode())
    def test_restore_refuses_to_overwrite(self):
        self.post('save',dict(project=1,section=server.SECTIONS[0],title='已有',body='正文'))
        self.assertEqual(self.post('restore',{})[1],400)
        self.assertEqual(len(server.state()['entries']),1)
    def test_rename_preserves_writing(self):
        entry=dict(project=1,section=server.SECTIONS[0],title='正文',body='已有内容')
        entry['id']=self.post('save',entry)[0]['id']
        entry['body']='已有内容与后续'
        self.post('save',entry)
        before=server.state()
        self.assertEqual(self.post('rename',dict(project=1,title=' 新名字 '))[1],200)
        after=server.state()
        self.assertEqual(after['projects'][0]['title'],'新名字')
        self.assertEqual(before['entries'],after['entries'])
        self.assertEqual(before['activity'],after['activity'])
        self.assertEqual(self.post('rename',dict(project=1,title='  '))[1],400)
        with server.connect() as c:
            self.assertEqual(c.execute('SELECT count(*) FROM revisions').fetchone()[0],1)
    def test_template_excluded_but_new_writing_counts(self):
        result,status=self.post('template-outline',dict(project=1,template=2))
        self.assertEqual(status,200)
        self.assertEqual(result['added'],0)
        entry=server.state()['entries'][0]
        self.assertEqual(entry['section'],server.SECTIONS[1])
        self.assertEqual(entry['title'],'故事骨架 · 回家')
        self.assertEqual(len(server.state()['projects']),1)
        entry['body']+='我自己写的内容'
        self.assertEqual(self.post('save',entry)[0]['added'],7)
        self.assertEqual(server.state()['activity'][0]['added'],7)
    def test_clear_delete_and_restore(self):
        e=dict(project=1,section=server.SECTIONS[0],title='片段',body='保留旧的文字')
        e['id']=self.post('save',e)[0]['id']
        e['body']=''
        self.assertEqual(self.post('save',e)[1],200)
        self.assertEqual(server.state()['entries'][0]['body'],'')
        activity=server.state()['activity']
        self.assertEqual(self.post('delete-entry',e)[1],200)
        self.assertEqual(server.state()['entries'],[])
        self.assertEqual(len(server.state()['trash']),1)
        self.assertEqual(self.post('save',e)[1],400)
        self.assertEqual(self.post('restore-entry',e)[1],200)
        self.assertEqual(server.state()['entries'][0]['body'],'')
        self.assertEqual(server.state()['activity'],activity)
        with server.connect() as c:
            self.assertEqual(c.execute('SELECT body FROM revisions').fetchone()[0],'保留旧的文字')
    def test_delete_last_story_and_restore(self):
        self.post('save',dict(project=1,section=server.SECTIONS[0],title='正文',body='故事内容'))
        self.assertEqual(self.post('delete-project',dict(project=1))[1],200)
        self.assertEqual(server.state()['projects'],[])
        self.assertEqual(len(server.state()['project_trash']),1)
        self.assertEqual(self.post('restore-project',dict(project=1))[1],200)
        self.assertEqual(len(server.state()['projects']),1)
        self.assertEqual(server.state()['entries'][0]['body'],'故事内容')
    def test_template_locked_after_creation(self):
        result,status=self.post('project',dict(title='新的故事',template=9))
        self.assertEqual(status,200)
        pid=result['id']
        s=server.state()
        p=next(p for p in s['projects'] if p['id']==pid)
        self.assertEqual(p['template_locked'],1)
        self.assertEqual(p['template'],9)
        self.assertEqual(self.post('template-outline',dict(project=pid,template=2))[1],400)
        entries=[e for e in server.state()['entries'] if e['project']==pid]
        self.assertEqual(len(entries),1)
        self.assertEqual(entries[0]['title'],'故事骨架 · 不要回头')
        self.assertEqual(server.state()['activity'],[])
    def test_create_without_template(self):
        for data in ({'title':'自由故事'}, {'title':'', 'template':None}):
            result,status=self.post('project',data)
            self.assertEqual(status,200)
            pid=result['id']
            server.init()
            state=server.state()
            project=next(p for p in state['projects'] if p['id']==pid)
            self.assertIsNone(project['template'])
            self.assertEqual(project['title'],data['title'] or '未命名故事')
            self.assertFalse(any(e['project']==pid for e in state['entries']))
            self.assertEqual(self.post('save',dict(project=pid,section=server.SECTIONS[0],title='开头',body='自由写作'))[1],200)


if __name__ == '__main__': unittest.main()
