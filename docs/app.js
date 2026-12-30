'use strict';
const payload = window.PROFILE_DATA || {profile:{},github:{ready:false}};
const profile=payload.profile, gh=payload.github, stats=gh.stats||{};
const output=document.getElementById('output'), view=document.getElementById('terminal-scroll'), input=document.getElementById('command');
const history=[]; let historyIndex=0, solved=false;
const commands=['help','whoami','experience','skills','projects','repos','repo','stats','languages','prs','activity','contact','challenge','answer','history','clear','neofetch','sudo'];
const fmt=v=>typeof v==='number'?v.toLocaleString('en-US'):v??'—';
const line=(content='',kind='')=>{const el=document.createElement('div');el.className='log-line '+kind;el.textContent=String(content);output.append(el);return el;};
function link(label,url,kind=''){
  const el=line('',kind);
  try{const u=new URL(url);if(u.protocol!=='https:'||!['github.com','linkedin.com','www.linkedin.com'].includes(u.hostname))throw Error('unsafe');
    const a=document.createElement('a');a.href=u.href;a.textContent=label;a.target='_blank';a.rel='noopener noreferrer';el.append(a);
  }catch{el.textContent=label;}
  return el;
}
const ready=()=>{if(gh.ready)return true;line('Telemetry pending. Run the GitHub Actions workflow to populate public data.','info');return false;};
const header=t=>{line(t,'accent');};
function cmdHelp(){
  header('AVAILABLE COMMANDS');
  for(const [cmd,desc] of [
    ['whoami / neofetch','Identity & focus'],['experience / skills','Work and toolkit'],
    ['projects','Curated security lab'],['repos [filter]','List public repositories (including forks)'],
    ['repo <name>','Details on one repository'],['stats','Public repository & contribution counts'],
    ['languages','Language mix by source bytes'],['prs [open|merged|closed]','Recent external PRs & counts'],
    ['activity','Contribution calendar summary'],['contact','GitHub and LinkedIn'],
    ['challenge / answer <flag>','Mini security puzzle'],
    ['history / clear','Command history / reset screen']]){
    line(cmd.padEnd(30)+desc);
  }
}
function cmdWhoami(){
  header(profile.name||'Aadi Attrey');line(profile.role);line(profile.location+' · '+profile.education,'info');line(profile.bio);line();header('FOCUS');(profile.focus||[]).forEach(x=>line('› '+x));
}
function doCommand(raw){
  raw=raw.trim();if(!raw)return;
  history.push(raw);historyIndex=history.length;
  const [base,...rest]=raw.split(/\s+/), cmd=base.toLowerCase(), arg=rest.join(' ').trim(), filter=arg.toLowerCase();
  if(cmd==='clear'){output.replaceChildren();return;}
  line('visitor@aadi-27:~$ '+raw,'command');
  try{
    switch(cmd){
      case 'help':case '?':cmdHelp();break;
      case 'whoami':cmdWhoami();break;
      case 'neofetch':header('╭─ AADI-27 / SECURITY OS ─╮');line('│   ╔══╗    visitor shell');line('│   ║  ║    sandbox: UI only');line('│   ╚══╝    theme: black / violet');line('╰────────────────────────╯');cmdWhoami();break;
      case 'experience':header('EXPERIENCE');(profile.experience||[]).forEach(x=>line('› '+x));break;
      case 'skills':header('TOOLKIT');line((profile.skills||[]).join('  ·  '));break;
      case 'projects':header('SECURITY LAB / curated');for(const p of profile.projects||[]){line(p.name+' ['+p.status+']','accent');line('  '+p.description,'info');}break;
      case 'repos':{
        if(!ready())break;
        const rows=(filter==='originals'?(gh.repos||[]):(gh.all_repos||gh.repos||[]).filter(r=>[r.name,r.description,r.language].join(' ').toLowerCase().includes(filter)));
        header((filter==='originals'?'PUBLIC ORIGINAL REPOSITORIES':'PUBLIC OWNED REPOSITORIES')+' ('+rows.length+')');
        if(!rows.length)line('No matching repositories.','info');
        rows.forEach(r=>{link(r.name+(r.fork?' [fork]':'')+'   ['+r.language+']   ★ '+r.stars,r.url);if(r.description)line('  '+r.description,'info');});
        line('Use repos originals to exclude forks and the profile repo.','info');break;
      }
      case 'repo':{
        if(!arg){line('Usage: repo <name>','info');break;}if(!ready())break;
        const r=(gh.all_repos||gh.repos||[]).find(x=>x.name.toLowerCase()===filter);
        if(!r){line('Repository not found. Try repos <filter>.','error');break;}
        link(r.name,r.url,'accent');line(r.description||'No description');line('Language: '+r.language+' | Stars: '+r.stars+' | Forks: '+r.forks);line('Last push: '+(r.pushed_at||'Unknown')+(r.archived?' · Archived':''),'info');break;
      }
      case 'stats':
        if(!ready())break;
        header('GITHUB TELEMETRY');for(const [label,key] of [['Public owned repositories','repositories'],['Original code repositories','original_repositories'],['Stars on originals','stars'],['Forks of originals','forks'],['Contribution calendar (year)','contributions'],['Commit contributions (year)','commits'],['Issue contributions (year)','issues'],['PR contributions (year)','pull_requests'],['PR reviews (year)','reviews'],['External PRs open','external_open'],['External PRs merged','external_merged'],['External PRs closed unmerged','external_closed']])line(label.padEnd(32)+fmt(stats[key]));line('Calendar period: '+gh.period.start+' → '+gh.period.end,'info');break;
      case 'languages':
        if(!ready())break;header('LANGUAGE MIX / source bytes');
        if(!(gh.languages||[]).length)line('No measured languages.','info');
        for(const l of gh.languages||[])line(l.name.padEnd(16)+'█'.repeat(Math.round(l.percentage/5)).padEnd(20,'░')+' '+l.percentage.toFixed(1)+'%','accent');
        line('Original public repositories; profile repo and forks excluded. Not a measure of proficiency.','info');break;
      case 'prs':{
        if(filter&&!['open','merged','closed'].includes(filter)){line('Usage: prs [open|merged|closed]','info');break;}
        if(!ready())break;header('EXTERNAL PULL REQUESTS');line(fmt(stats.external_open)+' open · '+fmt(stats.external_merged)+' merged · '+fmt(stats.external_closed)+' closed unmerged','info');
        const rows=(gh.prs||[]).filter(p=>!filter||p.status===filter);
        if(!rows.length)line('No matching pull requests among the '+(gh.pr_limit||20)+' most recently updated.','info');
        rows.forEach(p=>{line('['+p.status.toUpperCase()+'] '+p.repo+' #'+p.number,p.status==='merged'?'good':'accent');link('  '+p.title,p.url);});
        line('Latest '+(gh.pr_limit||20)+' external PRs; counts use all matching public PRs. Closed excludes merged.','info');break;
      }
      case 'activity':{
        if(!ready())break;header('CONTRIBUTION CALENDAR');
        line('Period: '+gh.period.start+' → '+gh.period.end);line('Contribution count: '+fmt(stats.contributions));
        const weeks=gh.calendar||[], days=weeks.flatMap(w=>w.contributionDays);
        line('Active days: '+days.filter(d=>d.contributionCount>0).length);
        line('Peak day: '+Math.max(0,...days.map(d=>d.contributionCount))+' contributions');
        line('See telemetry dashboard below. Calendar may include publicly shared private contribution counts.','info');break;
      }
      case 'contact':header('CONNECT');for(const [label,url] of Object.entries(profile.links||{}))link(label+' ↗',url);break;
      case 'challenge':header('CHALLENGE: DECODE THE FLAG');line('A signal was intercepted: T1JCSVQ=');line('Hint: This is Base64, not encryption. Decode it and type answer <word>.','info');if(solved)line('Already solved in this session.','good');break;
      case 'answer':if(filter==='orbit'){solved=true;line('ACCESS GRANTED · FLAG{ORBIT}','good');line('Nice work. No systems were compromised.','info');}else line('Incorrect flag. Type challenge for the clue.','error');break;
      case 'history':history.forEach((h,i)=>line(String(i+1).padStart(3)+'  '+h));break;
      case 'sudo':line('No privilege escalation here. This is a portfolio, not a remote shell.','error');break;
      default:line("Command not found. Type help for available commands.",'error');
    }
  }catch{line('Command could not be completed. Try help or reload.','error');}
}
function execute(raw){doCommand(raw);input.value='';view.scrollTop=view.scrollHeight;input.focus({preventScroll:true});}
document.getElementById('command-form').addEventListener('submit',event=>{event.preventDefault();execute(input.value);});
document.getElementById('clear').addEventListener('click',()=>execute('clear'));
document.querySelectorAll('[data-command]').forEach(b=>b.addEventListener('click',()=>execute(b.dataset.command)));
input.addEventListener('keydown',e=>{
  if(e.key==='ArrowUp'){e.preventDefault();historyIndex=Math.max(0,historyIndex-1);input.value=history[historyIndex]||'';}
  if(e.key==='ArrowDown'){e.preventDefault();historyIndex=Math.min(history.length,historyIndex+1);input.value=history[historyIndex]||'';}
  if(e.key==='Tab'&&input.value.trim()&&!input.value.includes(' ')){
    const matches=commands.filter(c=>c.startsWith(input.value.toLowerCase()));
    if(matches.length){e.preventDefault();if(matches.length===1)input.value=matches[0]+' ';else {line(matches.join('  '),'info');view.scrollTop=view.scrollHeight;}}
  }
});
view.addEventListener('click',e=>{if(e.target===view)input.focus({preventScroll:true});});
if(gh.ready){
  document.getElementById('connection-label').textContent='Snapshot loaded';
  document.getElementById('sync-status').textContent='Synced';
  document.getElementById('metric-repos').textContent=fmt(stats.repositories);
  document.getElementById('metric-merged').textContent=fmt(stats.external_merged);
  document.getElementById('metric-activity').textContent=fmt(stats.contributions);
  document.getElementById('metric-stars').textContent=fmt(stats.stars);
  document.getElementById('sync-time').textContent='Snapshot: '+gh.updated_at.slice(0,10)+' UTC';
}
header('AADI / SECURITY PORTFOLIO');
line('[ OK ] Visitor shell initialized','good');
line(gh.ready?'[ OK ] GitHub public snapshot loaded':'[ .. ] GitHub snapshot pending — first workflow run required',gh.ready?'good':'info');
line();line('Welcome. Explore my projects, experience, and open-source work.');
line('Type help to see all commands, or choose a quick command.','info');
line();line('Try: whoami  ·  repos  ·  prs  ·  challenge','accent');
