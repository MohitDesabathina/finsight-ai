'use strict';
const h=React.createElement,{useState:S,useRef:R,useEffect:E}=React;
const p=(...content)=>h('p',null,...content);
const row=(...content)=>h('div',{className:'row'},...content);
const title=text=>h('h2',null,text);
const option=(value,text)=>h('option',{key:value,value},text);
const btn=(id,label,fn,props={})=>h('button',{id,type:'button',onClick:fn,...props},label);
const source=x=>x.source==='Synthetic'?'Synthetic example':'SEC filing';
const page=x=>x.title+' · p. '+x.page;
const coverage=x=>Math.round(x.coverage*100)+'% coverage';
const type=x=>h('span',{className:x.source==='Synthetic'?'tag synthetic':'tag'},source(x));
const params=data=>new URLSearchParams(data);
async function api(path,signal){
  const response=await fetch(path,{signal});
  if(!response.ok)throw Error(response.status===422?'Enter specific words or numbers.':'Request failed ('+response.status+'). Please retry.');
  return response.json();
}
function table(name,rows,evidence=[]){
  const [headers,...body]=rows;
  if(!headers)return null;
  const cells=body.map((r,i)=>h('tr',{key:i},...r.map((v,j)=>{
    const hit=evidence.some(e=>e.row===i+1&&(e.column==null||e.column===j));
    return h(j?'td':'th',{key:j,scope:j?undefined:'row'},hit?h('mark',null,v):v);
  })));
  return h('div',{className:'scroll',tabIndex:0,role:'region','aria-label':name},
    h('table',null,h('thead',null,h('tr',null,...headers.map((v,i)=>h('th',{key:i,scope:'col'},v)))),
    h('tbody',null,...cells)));
}
function Excerpt({x,evidence=[]}){
  const lines=x.text.split('\n').filter(s=>!s.includes('|'));
  return h('div',{className:'excerpt'},
    row(type(x),h('small',null,page(x))),
    h('h3',null,x.heading),
    ...lines.map((line,i)=>h('p',{key:i},evidence.some(e=>e.line===line)?h('mark',null,line):line)),
    table(page(x),x.table,evidence),
    h('div',{className:'group links'},
      h('a',{href:'/page/'+encodeURIComponent(x.id),target:'_blank',rel:'noreferrer'},'Page '+x.page+' JSON ↗'),
      x.source!=='Synthetic'&&h('a',{href:x.source,target:'_blank',rel:'noreferrer'},'View filing on SEC.gov ↗')));
}
function Explain({x}){
  const terms=x.matched.concat(x.missing);
  return h('section',{id:'coverage'},
    row(title('Why this page matched'),h('b',null,coverage(x))),
    h('progress',{value:x.coverage,max:1,'aria-label':'Query concept coverage'}),
    p(x.reason),
    h('div',{className:'terms'},...terms.map(s=>h('span',{key:s,className:x.missing.includes(s)?'absent':'present'},(x.missing.includes(s)?'Missing · ':'Found · ')+s))),
    p('Keyword rank '+(x.lexicalRank??'—')+' · Vector rank '+(x.vectorRank??'—')+'. Coverage counts normalized concepts, including synonyms. A high score alone cannot establish an answer.'));
}
function Evidence({x}){
  const values=x.evidence.filter(e=>e.value!=null);
  const lines=[...new Set(x.evidence.map(e=>e.line))];
  return h('div',{id:'evidence'},
    x.evidence.length?h(React.Fragment,null,
      h('h3',null,'Matched evidence'),
      values.length?table('Matched figures',[['Metric','Period','Value'],...values.map(e=>[e.metric,e.period,e.value])]):
        h('blockquote',null,...lines.map((s,i)=>h('p',{key:i},s))),
      h('small',null,page(x)+' · '+source(x))):
      h('p',{className:'warning'},'Insufficient evidence for a direct answer. Use this page as context only.'));
}
function Compare({base,current}){
  const [data,set]=S(null),[error,fail]=S(''),[retry,again]=S(0);
  E(()=>{
    const controller=new AbortController();
    fail('');
    api('/compare?'+params({left:base.id,right:current.id}),controller.signal)
      .then(d=>{if(!controller.signal.aborted)set(d)})
      .catch(e=>{if(!controller.signal.aborted)fail(e.message)});
    return ()=>controller.abort();
  },[base.id,current.id,retry]);
  return h('section',{id:'comparison'},title('Evidence comparison'),
    error?h('div',{role:'alert'},p(error),btn('retry','Retry comparison',()=>again(retry+1))):
    !data?p('Loading comparison…'):h(React.Fragment,null,
      p('Pinned page first. Compare the same metric and period only after checking units and source type.'),
      data.common.length?table('Shared figures',[['Metric','Period',page(data.left),page(data.right)],...data.common.map(c=>[c.metric,c.period,c.left,c.right])]):
        h('p',{className:'label'},'No shared metric and period. Review the passages separately.'),
      h('div',{className:'pair'},h(Excerpt,{x:data.left,evidence:base.evidence}),h(Excerpt,{x:data.right,evidence:current.evidence}))));
}
function exportCitations(entries){
  const citations=entries.map(({hit,query,version})=>({
    query,version,id:hit.id,title:hit.title,heading:hit.heading,page:hit.page,
    source:hit.source,sourceType:source(hit),supported:hit.supported,coverage:hit.coverage,
    matched:hit.matched,missing:hit.missing,reason:hit.reason,
    evidence:hit.evidence,context:hit.text
  }));
  const url=URL.createObjectURL(new Blob([JSON.stringify({citations},null,2)],{type:'application/json'}));
  const a=document.createElement('a');
  a.href=url;
  a.download='citations-'+entries.map(e=>e.hit.id).join('-')+'.json';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function App(){
  const [dark,theme]=S(()=>{try{return location.hash==='#dark'||(!location.hash&&localStorage.theme==='dark')}catch{return false}});
  const [q,edit]=S('Apple net sales'),[data,set]=S(null),[selected,select]=S(''),[error,fail]=S('');
  const [library,load]=S(null),[doc,scope]=S(''),[support,filter]=S(''),[pinned,pin]=S(null);
  const request=R(null);
  async function run(query,ask=false,documentId=doc){
    request.current?.abort();
    const controller=request.current=new AbortController();
    edit(query);scope(documentId);fail('');select('');set(null);
    const options={q:query.trim(),ask};
    if(documentId)options.doc=documentId;
    try{
      const d=await api('/search?'+params(options),controller.signal);
      if(!controller.signal.aborted)set({...d,query:options.q});
    }catch(e){if(!controller.signal.aborted)fail(e.message)}
  }
  E(()=>{
    run(q);
    api('/documents').then(load).catch(()=>load({documents:[],unavailable:true}));
    return ()=>request.current?.abort();
  },[]);
  E(()=>{
    document.body.classList.toggle('dark',dark);
    try{localStorage.theme=dark?'dark':'light'}catch{}
  },[dark]);
  const hits=(data?.hits||[]).filter(x=>!support||(support==='evidence'?x.evidence.length:support==='table'?x.table.length:!x.evidence.length));
  const x=hits.find(hit=>hit.id===selected)||hits[0];
  const current=x?{hit:x,version:data.version,query:data.query}:null;
  const compare=pinned&&x&&pinned.hit.id!==x.id;
  const pages=data?.pages??library?.pages;
  const model=data?.model??library?.model;
  const examples=[['apple','Apple services'],['orchid','Orchid supplier risk'],['harbor','Harbor cash'],['cedar','Cedar workforce']];
  return h('main',null,
    h('header',null,h('div',{className:'brand'},'FinSight ',h('span',null,'AI')),
      h('div',{className:'group'},h('small',null,(pages??'—')+' indexed pages'),btn('theme',dark?'Light mode':'Dark mode',()=>theme(!dark)))),
    h('div',{className:'intro'},h('h1',null,'Search the filings'),p('One SEC filing excerpt and synthetic company reports · Local search')),
    h('form',{role:'search',onSubmit:e=>{e.preventDefault();run(q)}},
      h('input',{id:'query',type:'search',value:q,onChange:e=>edit(e.target.value),required:true,maxLength:200,'aria-label':'Search reports',placeholder:'Company, metric or risk'}),
      h('button',{type:'submit',className:'primary',id:'search'},'Search')),
    h('nav',{'aria-label':'Example searches'},h('small',null,'Try'),...examples.map(([id,label])=>
      btn(id,label,()=>{filter('');run(label,false,'')},{key:id}))),
    h('div',{className:'filters'},
      h('label',null,'Report',h('select',{id:'document',value:doc,disabled:!library||library.unavailable,onChange:e=>run(q,false,e.target.value)},
        option('','All reports'),...(library?.documents||[]).map(d=>option(d.doc,d.title+' · '+source(d))))),
      h('label',null,'Returned pages',h('select',{id:'support',value:support,onChange:e=>{filter(e.target.value);select('')}},
        option('','All matches'),option('evidence','With evidence'),option('table','With a table'),option('context','Context only'))),
      model?btn('ask','Ask local model',()=>run(q,true),{disabled:!q.trim()}):h('small',null,'Offline search only')),
    library?.unavailable&&p('Report filter unavailable. Search still covers all reports.'),
    h('div',{id:'status',role:'status'},error||(!data?'Searching…':!data.hits.length?'Insufficient evidence. Try another term.':
      hits.length+' of '+data.hits.length+' returned pages for “'+data.query+'”'+(!hits.length?' · Clear the page filter to see results.':''))),
    data?.answer&&h('div',{className:'answer'},h('b',null,'Local model · Top search result'),p(data.answer),
      data.citation&&p(data.citation.title+' · p. '+data.citation.page+' · '+source(data.citation))),
    pinned&&h('div',{className:'row pinned'},h('div',null,h('b',null,'Pinned · '+page(pinned.hit)),
      p(source(pinned.hit)+' · “'+pinned.query+'” · Select or search for another page to compare.')),btn('unpin','Remove pin',()=>pin(null))),
    x&&h('div',{className:'layout'},
      h('aside',null,h('h2',null,'Matching pages'),
        ...hits.map(hit=>btn(undefined,h(React.Fragment,null,type(hit),h('b',null,page(hit)),h('span',null,hit.heading),h('small',null,coverage(hit))),
          ()=>select(hit.id),{key:hit.id,className:'result','aria-pressed':x.id===hit.id}))),
      h('article',null,h('section',{'aria-label':'Page preview',id:'preview'},
        row(title('Page preview'),h('div',{className:'group'},
          btn('pin',compare?'Replace pin':'Pin page',()=>pin(current),{'aria-pressed':pinned?.hit.id===x.id}),
          btn('export',compare?'Export both citations':'Export citation',()=>exportCitations(compare?[pinned,current]:[current])))),
        h(Excerpt,{x,evidence:x.evidence}),h(Evidence,{x})),
        compare&&h(Compare,{key:pinned.hit.id+'|'+x.id,base:pinned.hit,current:x}),h(Explain,{x}))),
    h('footer',null,'Selected figures only. Check the original filing for context and units. Synthetic reports describe fictional companies. Citation JSON includes your submitted query.'));
}
ReactDOM.createRoot(document.getElementById('root')).render(h(App));
