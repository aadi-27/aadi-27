// Offline command behavior tests; a minimal DOM test double, not a browser.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
class Element{
  constructor(tag='DIV'){this.tagName=tag;this.children=[];this.dataset={};this.events={};this.value='';this._text='';this.attrs={};this.scrollHeight=0;this.scrollTop=0;}
  append(...els){this.children.push(...els);}
  appendChild(el){this.append(el);}
  replaceChildren(){this.children=[];this._text='';}
  addEventListener(name,fn){this.events[name]=fn;}
  setAttribute(name,val){this.attrs[name]=val;}
  focus(){}
  set textContent(v){this._text=String(v);this.children=[];}
  get textContent(){return this._text+this.children.map(e=>e.textContent).join('\n')}
}
const ids={};
const actions=['whoami','repos','prs','stats','projects','challenge'].map(t=>{let b=new Element('BUTTON');b.dataset.command=t;return b;});
const doc={documentElement:new Element('HTML'),getElementById:id=>ids[id]??(ids[id]=new Element()),
createElement:tag=>new Element(tag.toUpperCase()),
querySelectorAll:s=>s==='[data-command]'?actions:[]};
const payload=JSON.parse(fs.readFileSync(path.join(root,'docs/data.json')));
payload.github={ready:false, stats:{}, repos:[], prs:[], languages:[], calendar:[]};
const win={PROFILE_DATA:payload};
const ctx=vm.createContext({window:win,document:doc,URL,localStorage:{setItem(){},getItem(){return null}}});
vm.runInContext(fs.readFileSync(path.join(root,'docs/app.js'),'utf8'),ctx);
const run=command=>{ids.command.value=command;ids['command-form'].events.submit({preventDefault(){}})};
const out=()=>ids.output.textContent;
run('whoami');assert.match(out(),/Junior Security Analyst Trainee/);
run('repos');assert.match(out(),/Telemetry pending/);
run('challenge');assert.match(out(),/T1JCSVQ=/);
run('answer orbit');assert.match(out(),/FLAG\{ORBIT\}/);
run('clear');run('help');assert.doesNotMatch(out(),/Switch UI color|theme \[/i);
run('theme cyan');assert.match(out(),/Command not found/);
assert.equal(doc.documentElement.dataset.theme,undefined);
ids.command.events.keydown({key:'ArrowUp',preventDefault(){}});assert.equal(ids.command.value,'theme cyan');
ids.command.value='lang';ids.command.events.keydown({key:'Tab',preventDefault(){}});assert.equal(ids.command.value,'languages ');
run('clear');assert.equal(out(),'');
actions[0].events.click();assert.match(out(),/Aadi Attrey/);
run('<img src=x onerror=alert(1)>');assert.match(out(),/Command not found/);
assert.doesNotMatch(fs.readFileSync(path.join(root,'docs/index.html'),'utf8'),/data-theme|theme-card/);
assert.doesNotMatch(fs.readFileSync(path.join(root,'docs/style.css'),'utf8'),/data-theme|\.theme/);
// Test data-driven commands using synthetic records inside the test only.
Object.assign(payload.github.stats,{repositories:1,external_open:1,external_merged:1,external_closed:0,contributions:9});
Object.assign(payload.github,{ready:true,
  period:{start:'2026-01-01',end:'2026-12-31'},repos:[{name:'demo',description:'A test',language:'Python',stars:2,forks:0,url:'https://github.com/tester/demo'}],
  prs:[{status:'merged',repo:'upstream/demo',number:1,title:'test PR',url:'https://github.com/upstream/demo/pull/1'}],
  languages:[{name:'Python',percentage:100}],calendar:[]});
run('repos demo');assert.match(out(),/demo.*Python/);
run('repo demo');assert.match(out(),/Language: Python/);
run('prs merged');assert.match(out(),/\[MERGED\] upstream\/demo/);
run('languages');assert.match(out(),/100.0%/);
run('activity');assert.match(out(),/Contribution count: 9/);
console.log('Terminal command tests passed.');
