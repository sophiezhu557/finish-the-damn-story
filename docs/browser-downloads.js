/* Dependency-free Word Open XML export: uncompressed ZIP with CRC32. */
function writingZip(files) {
  const enc=new TextEncoder(),parts=[],directory=[];let offset=0;
  const header=(size)=>{const bytes=new Uint8Array(size);return [bytes,new DataView(bytes.buffer)];};
  for(const [name,text] of Object.entries(files)) {
    const filename=enc.encode(name),body=enc.encode(text);let crc=0xffffffff;
    for(const byte of body){crc^=byte;for(let i=0;i<8;i++)crc=(crc>>>1)^((crc&1)?0xedb88320:0);}crc=(crc^0xffffffff)>>>0;
    const [local,l]=header(30);l.setUint32(0,0x04034b50,true);l.setUint16(4,20,true);l.setUint32(14,crc,true);l.setUint32(18,body.length,true);l.setUint32(22,body.length,true);l.setUint16(26,filename.length,true);
    parts.push(local,filename,body);
    const [central,c]=header(46);c.setUint32(0,0x02014b50,true);c.setUint16(4,20,true);c.setUint16(6,20,true);c.setUint32(16,crc,true);c.setUint32(20,body.length,true);c.setUint32(24,body.length,true);c.setUint16(28,filename.length,true);c.setUint32(42,offset,true);directory.push(central,filename);offset+=30+filename.length+body.length;
  }
  const size=directory.reduce((n,x)=>n+x.length,0),[end,e]=header(22);e.setUint32(0,0x06054b50,true);e.setUint16(8,Object.keys(files).length,true);e.setUint16(10,Object.keys(files).length,true);e.setUint32(12,size,true);e.setUint32(16,offset,true);
  return new Blob([...parts,...directory,end],{type:'application/vnd.openxmlformats-officedocument.wordprocessingml.document'});
}
async function exportBrowserWord(){
  const state=await api('state'),project=state.projects.find(p=>p.id===P);
  const paragraphs=[project.title,'完成大于完美 · 正文有结尾，故事有结果'];
  for(const section of state.sections){paragraphs.push(section);for(const entry of state.entries.filter(e=>e.project===P&&e.section===section))paragraphs.push(entry.title,...entry.body.split('\n'));}
  const xml=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  const blob=writingZip({
    '[Content_Types].xml':'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
    '_rels/.rels':'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
    'word/document.xml':'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+paragraphs.map(p=>'<w:p><w:r><w:t xml:space="preserve">'+xml(p)+'</w:t></w:r></w:p>').join('')+'<w:sectPr/></w:body></w:document>'
  });
  const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='story.docx';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
