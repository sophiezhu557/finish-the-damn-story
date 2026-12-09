/* Browser-only storage for the GitHub Pages edition. No network or private database. */
(function (root) {
  'use strict';
  const clone = value => JSON.parse(JSON.stringify(value));
  const now = () => new Intl.DateTimeFormat('sv-SE', {timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}).format(new Date()).replace(' ', 'T');
  const count = s => Array.from(s.replace(/\s/g, '')).length;
  function createStore(storage, catalog, key = 'writing-pages-v1:' + location.pathname.replace(/[^/]*$/, '')) {
    const empty = () => ({projects:[],entries:[],revisions:[],activity:[],settings:[{key:'enabled',value:'true'},{key:'reminder',value:'20:30'}]});
    function read() {
      const saved = storage.getItem(key);
      if (!saved) return empty();
      try { const db=JSON.parse(saved); validate(db); return db; }
      catch (_) { throw Error('浏览器资料无法读取。请保留当前浏览器数据，勿清理存储。'); }
    }
    function validate(db) {
      if (!db || !['projects','entries','revisions','activity','settings'].every(k=>Array.isArray(db[k]))) throw Error('备份格式不正确');
      for (const table of ['projects','entries','revisions','activity']) {
        const ids=db[table].map(x=>x.id);
        if(ids.some(x=>!Number.isSafeInteger(x)||x<1)||new Set(ids).size!==ids.length)throw Error('备份记录编号无效');
      }
      if(db.projects.some(p=>typeof p.title!=='string'||(p.template!=null&&!catalog.templates[p.template])))throw Error('备份故事格式不正确');
      if(db.entries.some(e=>typeof e.body!=='string'||typeof e.title!=='string'||!catalog.sections.includes(e.section)||!db.projects.some(p=>p.id===e.project)))throw Error('备份片段格式不正确');
      if(db.revisions.some(r=>typeof r.body!=='string'||!db.entries.some(e=>e.id===r.entry)))throw Error('备份历史格式不正确');
      if(db.activity.some(a=>!Number.isFinite(a.added)||a.added<0||typeof a.day!=='string'||!db.projects.some(p=>p.id===a.project)))throw Error('备份进度格式不正确');
    }
    const next = rows => Math.max(0,...rows.map(x=>x.id))+1;
    async function api(path, data) {
      const [route,query='']=path.split('?'), q=new URLSearchParams(query), db=read();
      if(route==='state') {
        const activity=[];
        for(const row of db.activity){let a=activity.find(x=>x.project===row.project&&x.day===row.day);if(!a){a={project:row.project,day:row.day,added:0};activity.push(a);}a.added+=row.added;}
        return clone({...catalog,projects:db.projects.filter(x=>!x.deleted),project_trash:db.projects.filter(x=>x.deleted),entries:db.entries.filter(x=>!x.deleted),trash:db.entries.filter(x=>x.deleted),activity,settings:Object.fromEntries(db.settings.map(x=>[x.key,x.value])),today:now().slice(0,10)});
      }
      if(route==='history')return db.revisions.filter(x=>x.entry===Number(q.get('id'))).sort((a,b)=>b.id-a.id);
      if(route==='backup')return clone(db);
      let result={ok:true};
      const project=()=>{const p=db.projects.find(x=>x.id===Number(data.project));if(!p)throw Error('故事不存在');return p;};
      if(route==='project') {
        const template=data.template==null?null:Number(data.template), t=template==null?null:catalog.templates[template];
        if(template!=null&&!t)throw Error('模板不存在');
        const title=String(data.title||'').trim()||(t?t.title:'未命名故事');
        if(title.length>200)throw Error('故事名称最多200字');
        const id=next(db.projects);db.projects.push({id,title,template,template_locked:1,created:now(),deleted:null});
        if(t)db.entries.push({id:next(db.entries),project:id,section:catalog.sections[1],title:'故事骨架 · '+t.title,body:'极简情节：'+t.premise+'\n\n'+t.steps.map((s,i)=>(i+1)+'. '+s).join('\n'),updated:now(),deleted:null,template_id:template});
        result={id};
      } else if(route==='save') {
        if(project().deleted||!catalog.sections.includes(data.section))throw Error('分区或故事无效');
        let old=db.entries.find(e=>e.id===data.id&&e.project===Number(data.project)&&!e.deleted);
        if(data.id&&!old)throw Error('片段不存在');
        const body=String(data.body),title=String(data.title).trim()||'未命名片段';
        const maximum=Math.max(old?count(old.body):0,...db.revisions.filter(r=>r.entry===data.id).map(r=>count(r.body)));
        const added=Math.max(0,count(body)-maximum);
        if(old){if(old.body!==body)db.revisions.push({id:next(db.revisions),entry:old.id,body:old.body,created:old.updated});Object.assign(old,{title,body,section:data.section,updated:now()});}
        else{old={id:next(db.entries),project:Number(data.project),section:data.section,title,body,updated:now(),deleted:null,template_id:null};db.entries.push(old);}
        db.activity.push({id:next(db.activity),project:Number(data.project),day:now().slice(0,10),added});result={id:old.id,added};
      } else if(route==='rename') {
        const title=String(data.title).trim();if(!title||title.length>200)throw Error('故事名称需为1至200字');project().title=title;
      } else if(route==='delete-project'||route==='restore-project')project().deleted=route==='delete-project'?now():null;
      else if(route==='delete-entry'||route==='restore-entry') {
        const p=project(),e=db.entries.find(x=>x.id===Number(data.id)&&x.project===p.id);if(!e)throw Error('片段不存在');
        if(route==='restore-entry'&&e.template_id!=null&&p.template_locked&&p.template!==e.template_id)throw Error('故事模板已锁定，不能恢复其他模板');
        e.deleted=route==='delete-entry'?now():null;
      } else if(route==='settings') {
        for(const [key,value] of Object.entries(data)){const old=db.settings.find(x=>x.key===key);if(old)old.value=String(value);else db.settings.push({key,value:String(value)});}
      } else if(route==='restore') {
        if(db.entries.length)throw Error('恢复仅支持空资料库，避免覆盖现有写作。');
        validate(data);Object.assign(db,clone(data));
      } else throw Error('不支持的操作');
      // Commit once, after validation. Quota errors never replace the previous saved state.
      try{storage.setItem(key,JSON.stringify(db));}catch(_){throw Error('浏览器存储空间不足或不可用，尚未保存，请先复制正文并导出备份。');}
      return result;
    }
    return {api};
  }
  root.WritingBrowser={createStore};
})(globalThis);
