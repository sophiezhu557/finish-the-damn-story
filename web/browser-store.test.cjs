const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
require('./browser-store.js');
require('../docs/catalog.js');
function setup(){const data=new Map();return {data,store:WritingBrowser.createStore({getItem:k=>data.get(k)||null,setItem:(k,v)=>data.set(k,v)},WRITING_CATALOG,'test')};}
test('template/free creation, persistence and daily historical maximum',async()=>{
  const {store,data}=setup();
  const p=await store.api('project',{title:'',template:0});
  let s=await store.api('state');assert.equal(s.projects[0].title,WRITING_CATALOG.templates[0].title);assert.equal(s.entries.length,1);assert.equal(s.activity.length,0);
  const outline=s.entries[0];let r=await store.api('save',{...outline,body:outline.body+'自己的字'});assert.equal(r.added,4);
  const free=await store.api('project',{title:'',template:null});
  let e={project:free.id,section:WRITING_CATALOG.sections[0],title:'开头',body:'字'.repeat(300)};
  r=await store.api('save',e);assert.equal(r.added,300);e.id=r.id;
  e.body='';assert.equal((await store.api('save',e)).added,0);
  e.body='字'.repeat(310);assert.equal((await store.api('save',e)).added,10);
  assert.equal((await store.api('history?id='+e.id)).length,2);
  await store.api('delete-entry',e);assert.equal((await store.api('state')).trash.length,1);
  await assert.rejects(()=>store.api('save',e));await store.api('restore-entry',e);
  await store.api('rename',{project:free.id,title:'改名'});
  await store.api('delete-project',{project:free.id});assert.equal((await store.api('state')).project_trash.length,1);
  await store.api('restore-project',{project:free.id});
  const reopened=WritingBrowser.createStore({getItem:k=>data.get(k),setItem:(k,v)=>data.set(k,v)},WRITING_CATALOG,'test');
  s=await reopened.api('state');assert.equal(s.projects[1].title,'改名');assert.equal(s.projects[1].template,null);assert.equal(s.activity.find(x=>x.project===free.id).added,310);
});
test('backup roundtrip, invalid restore and quota failures preserve data',async()=>{
  const {store}=setup(),p=await store.api('project',{title:'备份',template:2});
  const backup=await store.api('backup'),other=setup().store;
  await other.api('restore',backup);assert.deepEqual(await other.api('backup'),backup);
  await assert.rejects(()=>other.api('restore',backup));
  const empty=setup().store;await assert.rejects(()=>empty.api('restore',{projects:[]}));assert.equal((await empty.api('state')).projects.length,0);
  const full=WritingBrowser.createStore({getItem:()=>JSON.stringify(backup),setItem:()=>{throw Error('QuotaExceededError');}},WRITING_CATALOG,'test');
  await assert.rejects(()=>full.api('rename',{project:p.id,title:'失败'}),/尚未保存/);assert.equal((await full.api('state')).projects[0].title,'备份');
});
test('built app syntax, project-subpath routing and static assets',()=>{
  const html=fs.readFileSync('docs/index.html','utf8');new Function(html.match(/<script>([\s\S]*?)<\/script>/)[1]);
  assert.ok(!html.includes("fetch('/api/"));assert.ok(!html.includes('href="/"'));assert.ok(!html.includes('/?page=')||!html.includes("'/?page="));
  assert.match(html,/不选模版，直接创建/);
  for(const name of ['catalog.js','browser-store.js','browser-downloads.js'])assert.ok(fs.existsSync('docs/'+name));
});
