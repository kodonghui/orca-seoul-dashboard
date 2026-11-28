// Run with CHROME_BIN and browser library/font environment set. Uses Node's built-in WebSocket.
import {spawn,spawnSync} from 'node:child_process';
import {mkdtempSync,rmSync,writeFileSync,mkdirSync,readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import net from 'node:net';
import {setTimeout as delay} from 'node:timers/promises';

const chrome=process.env.CHROME_BIN;
if(!chrome) throw Error('Set CHROME_BIN to an existing Chromium executable');
const dir=mkdtempSync(join(tmpdir(),'seoul-qa-'));
const db=join(dir,'dashboard.db');
function freePort(){return new Promise((resolve,reject)=>{const s=net.createServer();s.on('error',reject);s.listen(0,'127.0.0.1',()=>{const p=s.address().port;s.close(()=>resolve(p));})})}
const port=await freePort(),debug=await freePort();
const seed=`import sys,time\nfrom dashboard import storage,catalog,settings\ndb=storage.initialize(sys.argv[1]); catalog.refresh(db,int(time.time()),mapping=settings.load()['bot_projects']); db.close()`;
const seeded=spawnSync('python3',['-c',seed,db],{encoding:'utf8'});if(seeded.status!==0)throw Error('fixture catalog seed failed');
const app=spawn('python3',['-B','-m','dashboard','--bind','127.0.0.1','--port',String(port),'--host',`127.0.0.1:${port}`,'--db',db],{stdio:'ignore'});
let browser;
try {
 const url=`http://127.0.0.1:${port}`;
 for(let i=0;i<100;i++){try{const r=await fetch(url+'/api/summary');if(r.ok)break}catch{}await delay(100);if(i===99)throw Error('server did not start')}
 browser=spawn(chrome,['--headless','--no-sandbox','--disable-gpu','--hide-scrollbars',`--user-data-dir=${dir}/browser`,`--remote-debugging-port=${debug}`,url],{stdio:'ignore'});
 let page;
 for(let i=0;i<100;i++){try{const list=await (await fetch(`http://127.0.0.1:${debug}/json`)).json();page=list.find(x=>x.type==='page');if(page)break}catch{}await delay(100);if(i===99)throw Error('browser did not start')}
 const ws=new WebSocket(page.webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true})});
 let next=0, override=null,heldRequest=null;const pending=new Map();ws.addEventListener('message',e=>{const msg=JSON.parse(e.data);if(msg.id&&pending.has(msg.id)){const [resolve,reject]=pending.get(msg.id);pending.delete(msg.id);msg.error?reject(Error(msg.error.message)):resolve(msg.result)}else if(msg.method==='Fetch.requestPaused'){const data=override?.byUrl?Object.entries(override.byUrl).find(([key])=>msg.params.request.url.includes(key))?.[1]:override;if(data?.hold){heldRequest=msg.params.requestId;return}if(data&&(!data.match||msg.params.request.url.includes(data.match))){call('Fetch.fulfillRequest',{requestId:msg.params.requestId,responseCode:data.status,responseHeaders:[{name:'Content-Type',value:'application/json'}],body:Buffer.from(JSON.stringify(data.body)).toString('base64')}).catch(()=>{})}else call('Fetch.continueRequest',{requestId:msg.params.requestId}).catch(()=>{})}});
 const call=(method,params={})=>new Promise((resolve,reject)=>{const id=++next;pending.set(id,[resolve,reject]);ws.send(JSON.stringify({id,method,params}))});
 const evaluate=async expression=>{const result=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(result.exceptionDetails)throw Error(result.exceptionDetails.exception?.description||result.exceptionDetails.text);return result.result.value};
 await call('Runtime.enable');
 async function waitFor(expression,attempts=120){for(let i=0;i<attempts;i++){if(await evaluate(expression))return;await delay(100)}throw Error('page state timed out: '+expression)}
 async function clickHref(href){const target=await evaluate(`routeUrl(${JSON.stringify(href.slice(1))})`),h=JSON.stringify(target);await waitFor(`Array.from(document.querySelectorAll('a')).some(a=>a.getAttribute('href')===${h} && a.getClientRects().length)`);await evaluate(`Array.from(document.querySelectorAll('a')).find(a=>a.getAttribute('href')===${h} && a.getClientRects().length).click()`);await waitFor(`location.pathname+location.search===${h}`);await waitFor("!document.querySelector('#view .msg') && !document.querySelector('#view .panel')?.textContent.includes('불러오는 중입니다')");}
 await call('Emulation.setDeviceMetricsOverride',{width:393,height:852,deviceScaleFactor:1,mobile:true});
 // Replace the environment inset with a controlled value to exercise the CSS cascade.
 const safeTop=await evaluate(`(()=>{const style=document.querySelector('style');const css=style.textContent;try{style.textContent=css.replaceAll('env(safe-area-inset-top, 0px)','24px');return getComputedStyle(document.body).paddingTop}finally{style.textContent=css}})()`);
 if(safeTop!=='24px')throw Error('top safe area overridden: '+safeTop);
 await waitFor("document.querySelector('#view .verdict') !== null");
 async function pageCheck(){if(process.env.PAGE_CHECK){const report=await evaluate(readFileSync(process.env.PAGE_CHECK,'utf8'));console.log('page-check',report.viewport.width,JSON.stringify(report.counts));if(report.counts.warn)console.log('warnings',JSON.stringify(report.issues.filter(x=>x.level==='warn').slice(0,6)));if(!report.pass)throw Error(JSON.stringify(report.issues.filter(x=>x.level==='error').slice(0,6)));}}
 async function screenshot(name){if(process.env.QA_SCREENSHOT_DIR){await evaluate('new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>setTimeout(resolve,300))))');mkdirSync(process.env.QA_SCREENSHOT_DIR,{recursive:true});const result=await call('Page.captureScreenshot',{format:'png'});writeFileSync(join(process.env.QA_SCREENSHOT_DIR,name),Buffer.from(result.data,'base64'));}}
 let summary;
 for(let i=0;i<700;i++){summary=await (await fetch(url+'/api/summary')).json();if(summary.asOf&&summary.cards.cpu.busyPct!==null)break;await delay(100)}
 if(!summary?.asOf||summary.cards.cpu.busyPct===null)throw Error('real CPU delta not available');
 await evaluate('render(true)');await waitFor("document.querySelector('.cards .card .val')?.textContent!=='값 없음'");
 const expectedCpu=summary.cards.cpu.busyPct.toFixed(1)+'%';
 if(await evaluate("document.querySelector('.cards .card .val')?.textContent")!==expectedCpu)throw Error('status card does not match API');
 await pageCheck();await screenshot('status-393.png');
 await evaluate("document.querySelector('#view .cards a[href=\"/disk\"]').click()");await waitFor("location.pathname==='/disk' && document.querySelector('#view h1')?.textContent==='디스크'");
 await evaluate("navigate('/')");await waitFor("document.querySelector('#view .verdict')!==null");
 const projects=await (await fetch(url+'/api/projects')).json();const project=projects.items.find(x=>x.name==='orca-seoul-dashboard');if(!project)throw Error('dashboard project missing');
 const detail=await (await fetch(url+'/api/projects/'+encodeURIComponent(project.repoId))).json();
 const work=detail.paths.find(x=>x.path.endsWith('/orca-seoul-dashboard/build')&&x.workspaceId);if(!work)throw Error('test workspace missing');
 await clickHref('#resources/cpu');await waitFor("document.querySelector('#view h1')?.textContent==='자원'");
 const resourceApi=await (await fetch(url+'/api/metrics?range=24h&group=cpu')).json();await waitFor(`document.querySelector('#view')?.textContent.includes(${JSON.stringify(resourceApi.series[0].label)})`);
 if(!await evaluate("['1h','24h','7d','14d','90d'].every(x=>document.querySelector('#view button[data-range=\"'+x+'\"]'))"))throw Error('resource period controls incomplete');
 await waitFor("!!document.querySelector('button[data-range=\"7d\"]')");await evaluate("document.querySelector('button[data-range=\"7d\"]').click()");await waitFor("location.search.includes('range=7d') && document.querySelector('button[data-range=\"7d\"]')?.getAttribute('aria-pressed')==='true'");await call('Page.reload');await waitFor("document.querySelector('button[data-range=\"7d\"]')?.getAttribute('aria-pressed')==='true'");await evaluate('history.back()');await waitFor("location.pathname==='/resources' && !location.search.includes('range=7d')");
 const usage=await (await fetch(url+'/api/usage?range=1h')).json();if(!usage.items.length)throw Error('usage sample missing');
 const bucketHref='#bucket/'+usage.items[0].bucketId;await clickHref(bucketHref);await waitFor(`document.querySelector('#view h1')?.textContent===${JSON.stringify(usage.items[0].label)}`);
 await clickHref('#disk');await waitFor("document.querySelector('#view h1')?.textContent==='디스크'");
 const diskApi=await (await fetch(url+'/api/disk')).json();if(diskApi.usage.usedPct!=null){const expected=diskApi.usage.usedPct.toFixed(1)+'%';await waitFor(`document.querySelector('#view')?.textContent.includes(${JSON.stringify(expected)})`)}
 // Supply a measured workspace category to verify the approved disclosure and links.
 override={status:200,body:{...diskApi,forecast:{...diskApi.forecast,status:'insufficient_history',historyDays:2},cleanup:{...diskApi.cleanup,lastApplied:null,lastDryRun:{at:new Date().toISOString(),plannedBytes:1_180_000_000}},breakdown:{consistent:true,categories:[{category:'workspace',label:'작업공간',bytes:20,pct:50,measuredAt:null,top:[{label:'시험 프로젝트',path:'~/work',bytes:20,repoId:project.repoId}]},{category:'tmp',label:'임시 파일',bytes:7600000000,pct:23.03,measuredAt:null,top:[]},{category:'unattributed',label:'귀속 불명',bytes:200,pct:1,measuredAt:null,top:[{label:'소속 없음',path:'~/unknown',bytes:200}]}]}}};
 await call('Fetch.enable',{patterns:[{urlPattern:'*/api/disk'}]});await evaluate("navigate('/disk')");
 await waitFor("document.querySelector('#view details summary')!==null");
 await waitFor("document.querySelector('#view').textContent.includes('판단 보류 · 기록 2.0일') && document.querySelector('#view').textContent.includes('23.0%') && document.querySelector('#view').textContent.includes('아직 실제 정리 없음') && (Date.now()>=Date.parse('2026-11-28T19:00:00Z') || document.querySelector('#view').textContent.includes('첫 정리 예정 11/29 04:00')) && document.querySelector('#view').textContent.includes('시험 실행') && document.querySelector('#view').textContent.includes('지울 예정 1.1GB')");
 await evaluate("(async()=>{const realNow=Date.now;Date.now=()=>Date.parse('2026-11-28T19:00:01Z');try{await render()}finally{Date.now=realNow}})()");
 if(await evaluate("document.querySelector('#view').textContent.includes('첫 정리 예정')"))throw Error('past first cleanup shown as future');
 await evaluate("document.querySelector('#view details summary').click()");
 await waitFor("document.querySelector('#view .brk meter')!==null && document.querySelector('#view details[open]')!==null");
 await evaluate("Array.from(document.querySelectorAll('#view .brk details')).find(d=>d.textContent.includes('귀속 불명')).querySelector('summary').click()");
 await waitFor("Array.from(document.querySelectorAll('#view .brk details[open]')).some(d=>d.textContent.includes('소속 없음') && d.textContent.includes('200B') && !d.querySelector('a'))");
 await clickHref('#project/'+encodeURIComponent(project.repoId));await waitFor(`document.querySelector('#view h1')?.textContent===${JSON.stringify(project.name)}`);
 await evaluate("navigate('/disk')");await waitFor("document.querySelector('#view details summary')!==null");
 await clickHref('#resources/disk/14d');await waitFor("location.pathname==='/resources' && location.search.includes('group=disk') && location.search.includes('range=14d')");
 await call('Fetch.disable');override=null;
 await clickHref('#projects');await waitFor("document.querySelector('#view h1')?.textContent==='프로젝트와 봇'");await waitFor("document.querySelector('#view')?.textContent.includes('보관된 기록')");
 await clickHref('#projects/bots');await waitFor("location.search==='?view=bots' && document.querySelector('#view h2')?.textContent==='봇'");
 const bots=await (await fetch(url+'/api/bots')).json(),browseBot=bots.items.find(x=>x.homeWorkspaceId);if(!browseBot)throw Error('actual bot home unavailable');
 await waitFor(`Array.from(document.querySelectorAll('#view .row')).some(e=>e.textContent.includes(${JSON.stringify(browseBot.name)}) && e.textContent.includes(${JSON.stringify(browseBot.linkedProject?.name||'연결 안 됨')}) && e.textContent.includes(${browseBot.homeBytes===null?JSON.stringify('측정 전'):`bytes(${browseBot.homeBytes})`}))`);
 await clickHref('#browse/'+encodeURIComponent(browseBot.homeWorkspaceId));await waitFor(`document.querySelector('#view h1')?.textContent===${JSON.stringify(browseBot.name)}`);
 await clickHref('#projects');await waitFor("document.querySelector('#view h2')?.textContent==='프로젝트'");
 await clickHref('#project/'+encodeURIComponent(project.repoId));await waitFor(`document.querySelector('#view h1')?.textContent===${JSON.stringify(project.name)}`);
 if(!await evaluate("!!document.querySelector('#view details summary')"))throw Error('archived disclosure missing');
 await clickHref('#browse/'+encodeURIComponent(work.workspaceId));await waitFor(`document.querySelector('#view h1')?.textContent===${JSON.stringify(work.label)}`);
 const listingApi=await (await fetch(url+'/api/browse/'+encodeURIComponent(work.workspaceId)+'?path=')).json();
 const listingNames=await evaluate("Array.from(document.querySelectorAll('#file-entries .file-row')).map(e=>e.dataset.fileName)");
 if(listingNames.join('\n')!==listingApi.entries.map(x=>x.name).join('\n') || listingApi.entries.some((x,i,a)=>x.type==='dir'&&a.slice(0,i).some(y=>y.type!=='dir')))throw Error('folder listing order differs from directory-first API');
 if(await evaluate("getComputedStyle(document.querySelector('#view .file-header')).display!=='none' || document.querySelector('#view .file-time').getBoundingClientRect().top<=document.querySelector('#view .file-name').getBoundingClientRect().top"))throw Error('mobile folder rows are not two lines');
 await evaluate("document.querySelector('[data-file-sort=size]').click()");
 const sortedSizes=await evaluate("Array.from(document.querySelectorAll('#file-entries [data-file-size]')).map(e=>Number(e.dataset.fileSize))");
 if(sortedSizes.some((n,i)=>i && sortedSizes[i-1]<n))throw Error('folder size sorting failed');
 await clickHref('#preview/'+encodeURIComponent(work.workspaceId)+'/README.md');await waitFor("document.querySelector('#view h1')?.textContent==='README.md'");
 const previewApi=await (await fetch(url+'/api/preview/'+encodeURIComponent(work.workspaceId)+'?path=README.md')).json();if(previewApi.kind!=='text')throw Error('README preview not text');const firstLine=previewApi.text.split('\n')[0];if(await evaluate("document.querySelector('#view .code li')?.textContent")!==firstLine)throw Error('preview does not match API');
 if(!await evaluate(`!!document.querySelector('#view .code ol') && document.querySelector('#view').textContent.includes(bytes(${previewApi.bytes}))`))throw Error('text preview lacks line numbers or size');
 if(await evaluate("!!document.querySelector('#view a[download], #view button[data-delete], #view button[data-save]') || Array.from(document.querySelectorAll('#view button,#view a')).some(e=>/삭제|저장|내려받기/.test(e.textContent))"))throw Error('preview exposes a write or download action');
 await clickHref('#browse/'+encodeURIComponent(work.workspaceId));
 for(const folder of ['docs','docs/12-qa','docs/12-qa/runs','docs/12-qa/runs/2026-11-27-preview-2'])await clickHref('#browse/'+encodeURIComponent(work.workspaceId)+'/'+encodeURIComponent(folder));
 await clickHref('#preview/'+encodeURIComponent(work.workspaceId)+'/'+encodeURIComponent('docs/12-qa/runs/2026-11-27-preview-2/status-1366.png'));
 await waitFor("document.querySelector('#view img')?.complete && document.querySelector('#view img').naturalWidth>0");
 if(await evaluate("document.querySelector('#view img').getBoundingClientRect().width > document.querySelector('#view').getBoundingClientRect().width || document.documentElement.scrollWidth>document.documentElement.clientWidth"))throw Error('image preview overflows the viewport');
 if(await evaluate("!!document.querySelector('#view a[download]') || Array.from(document.querySelectorAll('#view button,#view a')).some(e=>/삭제|저장|내려받기/.test(e.textContent))"))throw Error('image preview exposes a write or download action');

 await clickHref('#alerts');await waitFor("document.querySelector('#view h1')?.textContent==='경고'");
 await clickHref('#status');await waitFor("document.querySelector('#view .verdict') !== null");await clickHref('#collector');await waitFor("document.querySelector('#view h1')?.textContent==='수집기 상태'");
 const collectorApi=await (await fetch(url+'/api/collector')).json();if(collectorApi.jobs.length!==10)throw Error('collector job count incorrect');await waitFor("document.querySelector('#view')?.textContent.includes('호스트 표본')");
 await call('Emulation.setDeviceMetricsOverride',{width:1366,height:900,deviceScaleFactor:1,mobile:false});
 await clickHref('#status');await waitFor("document.querySelector('#view .verdict') !== null");
 await pageCheck();await screenshot('status-1366.png');
 if(process.env.PAGE_CHECK){
   const checks=[['status',"document.querySelector('#view .verdict')!==null"],['resources',"document.querySelector('#view h1')?.textContent==='자원'"],['bucket/'+usage.items[0].bucketId,`document.querySelector('#view h1')?.textContent===${JSON.stringify(usage.items[0].label)}`],['disk',"document.querySelector('#view h1')?.textContent==='디스크'"],['projects',"document.querySelector('#view h1')?.textContent==='프로젝트와 봇'"],['project/'+encodeURIComponent(project.repoId),`document.querySelector('#view h1')?.textContent===${JSON.stringify(project.name)}`],['browse/'+encodeURIComponent(work.workspaceId),`document.querySelector('#view h1')?.textContent===${JSON.stringify(work.label)}`],['preview/'+encodeURIComponent(work.workspaceId)+'/README.md',"document.querySelector('#view h1')?.textContent==='README.md'"],['alerts',"document.querySelector('#view h1')?.textContent==='경고'"],['collector',"document.querySelector('#view h1')?.textContent==='수집기 상태'"]];
   for(const width of [360,393,768,1024,1366,1440]){
     await call('Emulation.setDeviceMetricsOverride',{width,height:width<=393?852:900,deviceScaleFactor:1,mobile:width<=767});
     for(const [route,condition] of checks){await evaluate(`navigate(routeUrl(${JSON.stringify(route)}))`);await waitFor(condition);if((width===393||width===1366)&&route==='resources'){const height=await evaluate("document.querySelector('#view .panel .chart svg')?.getBoundingClientRect().height");if(height!==(width===393?200:320))throw Error('resource chart height: '+height)}if(width===1366&&(route==='projects'||route==='resources')){const selector=route==='projects'?'.project-row':'.resource-row';const ordered=await evaluate(`Array.from(document.querySelector('#view ${selector}')?.children||[]).map(e=>e.getBoundingClientRect().x)`);if(ordered.length!==4 || ordered.some((x,i)=>i>0&&x<=ordered[i-1]) || await evaluate(`getComputedStyle(document.querySelector('#view ${route==='projects'?'.project-header':'.resource-header'}')).display==='none'`))throw Error('desktop rows are not four columns: '+route)}if(width===1366&&route.startsWith('browse/')){const columns=await evaluate("Array.from(document.querySelectorAll('#view .file-row:first-child > span')).map(e=>({x:e.getBoundingClientRect().x,y:e.getBoundingClientRect().y}))");if(columns.length!==4 || !([0,2,1,3].map(i=>columns[i].x).every((x,i,a)=>i===0||x>a[i-1])) || await evaluate("getComputedStyle(document.querySelector('#view .file-header')).display==='none'"))throw Error('desktop folder rows are not four columns')}await pageCheck()}
   }
   await call('Emulation.setEmulatedMedia',{features:[{name:'prefers-color-scheme',value:'dark'}]});
   for(const width of [393,1366]){
     await call('Emulation.setDeviceMetricsOverride',{width,height:width===393?852:900,deviceScaleFactor:1,mobile:width===393});
     for(const [route,condition] of checks){await evaluate(`navigate(routeUrl(${JSON.stringify(route)}))`);await waitFor(condition);await pageCheck()}
   }
   await call('Emulation.setEmulatedMedia',{features:[]});
 }
 // Client-only fault injection; these do not count as real-server error responses.
 override={hold:true};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/summary'}]});
 await evaluate("location.href='/'");await waitFor("document.querySelectorAll('#view .skel').length>=6");
 for(let i=0;i<100&&!heldRequest;i++)await delay(100);if(!heldRequest)throw Error('loading request not held');
 await call('Fetch.fulfillRequest',{requestId:heldRequest,responseCode:200,responseHeaders:[{name:'Content-Type',value:'application/json'}],body:Buffer.from(JSON.stringify(summary)).toString('base64')});heldRequest=null;
 await waitFor("document.querySelector('#view .verdict')!==null");
 async function injected(status,body,expected){override={status,body};await evaluate("location.href='/'");await waitFor(`document.querySelector('#view')?.textContent.includes(${JSON.stringify(expected)})`)}
 const problem=(status,title)=>({title,status,code:'internal',traceId:'0123456789abcdef'});
 const levelsForTest=status=>({ok:'괜찮음',warning:'주의',critical:'위험',unknown:'확인 불가'}[status]);
 await injected(503,problem(503,'데이터를 준비하는 중입니다'),'데이터를 준비하는 중입니다');
 if(await evaluate("document.querySelectorAll('#view .cards .skel').length")!==5)throw Error('preparing state lost card skeletons');
 override={status:200,body:summary};await waitFor("document.querySelector('#view .verdict')!==null");
 const exampleAlerts=[{name:'디스크 위험',level:'critical',ruleId:'disk_used_pct'},{name:'메모리 주의',level:'warning',ruleId:'mem_available_pct'},{name:'CPU 주의',level:'warning',ruleId:'cpu_busy_pct'}].map(a=>({...a,openedAt:new Date().toISOString(),lastValue:87,threshold:85}));
 await injected(200,{...summary,status:'critical',reasons:exampleAlerts,moreReasons:0,openAlerts:exampleAlerts},'디스크 위험');
 await waitFor("document.querySelector('#view .verdict .big')?.textContent==='위험' && ['디스크 위험','메모리 주의','CPU 주의'].every(x=>document.querySelector('#view .verdict').textContent.includes(x))");
 await waitFor("Array.from(document.querySelectorAll('#view .panel a.row')).some(e=>e.textContent.includes('CPU 주의') && e.textContent.includes('주의') && e.textContent.includes('0분 전') && e.textContent.includes('현재 87.0 / 기준 85.0'))");
 await clickHref('#resources/cpu/1h');await waitFor("location.pathname==='/resources' && location.search.includes('group=cpu') && location.search.includes('range=1h')");
 await evaluate("navigate('/')");await waitFor("document.querySelector('#view .verdict .big')?.textContent==='위험'");
 const exampleCards={...summary.cards,disk:{...summary.cards.disk,usedPct:37,availBytes:57*1073741824,level:'ok'}};
 await injected(200,{...summary,status:'ok',unknownReason:null,reasons:[],openAlerts:[],cards:exampleCards},'37.0%');
 await waitFor("Array.from(document.querySelectorAll('#view .card')).some(e=>e.textContent.includes('디스크') && e.textContent.includes('37.0%') && e.textContent.includes('57.0GB') && e.textContent.includes('괜찮음'))");
 await waitFor("document.querySelector('#view .panel').textContent.includes('열린 경고가 없습니다')");
 const warningCards={...summary.cards,disk:{...summary.cards.disk,level:'warning'}};
 await injected(200,{...summary,status:'warning',reasons:[{name:'디스크 주의'}],cards:warningCards,openAlerts:[{name:'디스크 주의',level:'warning',ruleId:'disk_used_pct',openedAt:new Date().toISOString()}]},'디스크 주의');
 await waitFor("document.querySelector('#view .verdict .big')?.textContent==='주의' && Array.from(document.querySelectorAll('#view .card')).some(e=>e.textContent.includes('디스크') && e.textContent.includes('주의'))");
 if(!await evaluate("!!(document.querySelector('#view .panel').compareDocumentPosition(document.querySelector('#view .cards')) & Node.DOCUMENT_POSITION_FOLLOWING)"))throw Error('open alerts must precede cards');
 await injected(421,problem(421,'이 주소로는 열 수 없습니다'),'이 주소로는 열 수 없습니다');
 await waitFor("document.querySelector('#view').textContent.includes('orca-seoul.tail59da22.ts.net:8790')");
 await injected(500,problem(500,'오류'),'불러오지 못했습니다');
 await waitFor("document.querySelector('#view')?.textContent.includes('0123456789abcdef')");
 const blankCards={...summary.cards,cpu:{...summary.cards.cpu,busyPct:null,stealPct:null},memory:{...summary.cards.memory,availableBytes:null,availablePct:null},disk:{...summary.cards.disk,usedPct:null,availBytes:null},load:{...summary.cards.load,load1:null,load5:null,load15:null},pressure:{...summary.cards.pressure,cpuSomeAvg60:null,memSomeAvg60:null,ioSomeAvg60:null}};
 await injected(200,{...summary,status:'unknown',unknownReason:'no_samples',asOf:null,staleMinutes:0,cards:blankCards},'첫 표본을 기다리는 중');
 await waitFor("document.querySelectorAll('#view .cards .val').length===5 && Array.from(document.querySelectorAll('#view .cards .val')).every(e=>e.textContent==='값 없음')");
 const oldTime=new Date(Date.now()-4*60000).toISOString(),oldCards=Object.fromEntries(Object.entries(summary.cards).map(([key,value])=>[key,{...value,measuredAt:oldTime}]));
 await injected(200,{...summary,status:'unknown',unknownReason:'collector_stale',staleMinutes:4,asOf:oldTime,cards:oldCards},'수집기가 4분 동안 기록하지 않음');
 if(await evaluate("document.querySelector('#view')?.textContent.includes('괜찮음')"))throw Error('stale page incorrectly reports okay');
 await waitFor("document.querySelectorAll('#view .cards .stale').length===5 && document.querySelector('#view .cards').textContent.includes('4분 전') && Array.from(document.querySelectorAll('#view a')).some(a=>a.textContent==='수집기 상태')");
 await injected(200,summary,levelsForTest(summary.status));
 override={status:500,body:problem(500,'오류')};await evaluate('render(true)');
 await waitFor("document.querySelector('#view .stalebar [data-retry]') && document.querySelector('#view .cards .card')");
 await call('Fetch.disable');override=null;
 await evaluate("navigate('/resources?group=cpu&range=24h')");await waitFor("resourcesCache.series?.key==='24h:cpu' && resourcesCache.usage?.key==='24h:cpu'");
 override={status:500,body:problem(500,'오류'),match:'/api/metrics'};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/metrics*'}]});
 await evaluate('render(true)');await waitFor("document.querySelector('#view')?.textContent.includes('불러오지 못했습니다') && document.querySelector('#view')?.textContent.includes('작업공간별 자원') && document.querySelector('#view').textContent.includes('분 전 값') && document.querySelector('#view').textContent.includes('0123456789abcdef') && document.querySelector('#view [data-retry]')");
 await call('Fetch.disable');override=null;await evaluate("navigate('/alerts')");await waitFor("alertsCache.alerts && alertsCache.services");
 override={status:500,body:problem(500,'오류'),match:'/api/services/failed'};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/services/failed'}]});
 await evaluate('render(true)');await waitFor("document.querySelector('#view')?.textContent.includes('불러오지 못했습니다') && document.querySelector('#view')?.textContent.includes('열린 경고') && document.querySelector('#view').textContent.includes('분 전 값') && document.querySelector('#view').textContent.includes('0123456789abcdef') && document.querySelector('#view [data-retry]')");
 await call('Fetch.disable');override=null;
 await evaluate("navigate('/resources?group=cpu&range=24h')");await waitFor("resourcesCache.series?.key==='24h:cpu' && resourcesCache.usage?.key==='24h:cpu' && document.querySelector('#view h1')?.textContent==='자원'");
 override={status:500,body:problem(500,'오류')};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/usage?*'}]});await evaluate('render(true)');
 await waitFor("document.querySelector('#view').textContent.includes('분 전 값') && document.querySelector('#view').textContent.includes('최근 흐름') && document.querySelector('#view [data-retry]')");await call('Fetch.disable');override=null;
 await evaluate("navigate('/alerts')");await waitFor("alertsCache.alerts && alertsCache.services && document.querySelector('#view h1')?.textContent==='경고'");
 override={status:500,body:problem(500,'오류')};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/alerts?*'}]});await evaluate('render(true)');
 await waitFor("document.querySelector('#view').textContent.includes('분 전 값') && document.querySelector('#view').textContent.includes('실패한 서비스') && document.querySelector('#view [data-retry]')");await call('Fetch.disable');override=null;
 // Exercise first-load and background errors for every screen using the same real catalogue.
 const failures=[
  ['/', '/api/summary',"document.querySelector('#view .verdict')!==null",false],
  ['/resources?group=cpu&range=24h','/api/metrics',"document.querySelector('#view h1')?.textContent==='자원'",true],
  ['/resources/'+usage.items[0].bucketId,'/api/usage/'+usage.items[0].bucketId,"document.querySelector('#view h1')!==null",false],
  ['/disk','/api/disk',"document.querySelector('#view h1')?.textContent==='디스크'",false],
  ['/projects','/api/projects',"document.querySelector('#view h1')?.textContent==='프로젝트와 봇'",false],
  ['/projects/'+encodeURIComponent(project.repoId),'/api/projects/'+encodeURIComponent(project.repoId),"document.querySelector('#view h1')!==null",false],
  ['/browse/'+encodeURIComponent(work.workspaceId),'/api/browse/'+encodeURIComponent(work.workspaceId),"document.querySelector('#view h1')!==null",false],
  ['/file/'+encodeURIComponent(work.workspaceId)+'?path=README.md','/api/preview/'+encodeURIComponent(work.workspaceId),"document.querySelector('#view h1')?.textContent==='README.md'",null],
  ['/alerts','/api/services/failed',"document.querySelector('#view h1')?.textContent==='경고'",true],
  ['/collector','/api/collector',"document.querySelector('#view h1')?.textContent==='수집기 상태'",false]
 ];
 for(const [route,endpoint,condition,partial] of failures){
  console.log('error-case',route);
  await evaluate('resourcesCache={series:null,usage:null};alertsCache={alerts:null,services:null};ready=false');
  override={status:500,body:problem(500,'오류')};await call('Fetch.enable',{patterns:[{urlPattern:'*'+endpoint+'*'}]});
  await evaluate(`navigate(${JSON.stringify(route)})`);
  await waitFor("document.querySelector('#view')?.textContent.includes('불러오지 못했습니다') && document.querySelector('#view').textContent.includes('0123456789abcdef') && document.querySelector('#view [data-retry]')");
  await call('Fetch.disable');override=null;
  if(partial===null)continue;
  await evaluate(`navigate(${JSON.stringify(route)})`);await waitFor(condition);
  if(route.startsWith('/resources?'))await waitFor("resourcesCache.series && resourcesCache.usage");
  if(route==='/alerts')await waitFor("alertsCache.alerts && alertsCache.services");
  override={status:500,body:problem(500,'오류')};await call('Fetch.enable',{patterns:[{urlPattern:'*'+endpoint+'*'}]});await evaluate('render(true)');
  await waitFor(partial?"document.querySelector('#view').textContent.includes('분 전 값') && document.querySelector('#view [data-retry]')":"document.querySelector('#view .stalebar [data-retry]')");
  await call('Fetch.disable');override=null;
 }
 console.log('PASS: injected initial and background errors across 10 screen types');
 const loadingCounts=[8,8,6,7,6,10,11,4,11];
 for(const [[route,endpoint,condition],expected] of failures.slice(1).map((item,i)=>[item,loadingCounts[i]])){
  await evaluate('ready=false');heldRequest=null;override={hold:true};await call('Fetch.enable',{patterns:[{urlPattern:'*'+endpoint+'*'}]});
  await evaluate(`navigate(${JSON.stringify(route)})`);
  await waitFor(`document.querySelectorAll('#view .skel').length===${expected}`);
  for(let i=0;i<100&&!heldRequest;i++)await delay(100);if(!heldRequest)throw Error('loading request was not held: '+route);
  override=null;await call('Fetch.continueRequest',{requestId:heldRequest});heldRequest=null;await call('Fetch.disable');await waitFor(condition);
 }
 console.log('PASS: nine additional loading layouts');
 for(const [route,endpoint,condition] of (process.env.QA_FAST?[]:failures.slice(1))){
  console.log('preparing-case',route);
  await evaluate('resourcesCache={series:null,usage:null};alertsCache={alerts:null,services:null};ready=false');
  override={status:503,body:problem(503,'데이터를 준비하는 중입니다')};await call('Fetch.enable',{patterns:[{urlPattern:'*'+endpoint+'*'}]});
  await evaluate(`navigate(${JSON.stringify(route)})`);await waitFor("document.querySelector('#view')?.textContent.includes('데이터를 준비하는 중입니다')");
  await call('Fetch.disable');override=null;
  await waitFor(`(${condition}) && !document.querySelector('#view').textContent.includes('데이터를 준비하는 중입니다')`,300);
 }
 if(!process.env.QA_FAST)console.log('PASS: nine additional preparing states automatically recover');
 const nowForGap=Date.now(),gapTimes=Array.from({length:9},(_,i)=>new Date(nowForGap-(8-i)*60000).toISOString());
 const gapSeries={...resourceApi,range:'1h',historyStart:gapTimes[0],series:[{...resourceApi.series[0],t:gapTimes,v:[20,30,null,null,null,null,null,40,50]}]};
 override={status:200,body:gapSeries};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/metrics?*'}]});
 await evaluate("navigate('/resources?group=cpu&range=1h')");await waitFor("document.querySelectorAll('#view .chart svg polyline').length===2 && document.querySelector('#view .chart svg rect') && document.querySelector('#view').textContent.includes('기록 없음') && document.querySelector('#view').textContent.includes('기록 시작')");
 const partialTimes=Array.from({length:60},(_,i)=>new Date(nowForGap-(59-i)*60000).toISOString());
 override={status:200,body:{...resourceApi,range:'1h',historyStart:partialTimes[50],series:[{...resourceApi.series[0],t:partialTimes,v:[...Array(50).fill(null),...Array.from({length:10},(_,i)=>i+10)]}]}};
 await evaluate('render()');await waitFor("document.querySelector('#view .chart svg rect')?.getAttribute('x')==='0.00' && Number(document.querySelector('#view .chart svg rect')?.getAttribute('width'))>80 && document.querySelector('#view').textContent.includes('기록 시작')");
 await call('Fetch.disable');override=null;
 const emptyMetric={...resourceApi,range:'1h',points:0,historyStart:null,series:resourceApi.series.map(x=>({...x,t:[],v:[]}))};
 override={byUrl:{'/api/metrics':{status:200,body:emptyMetric},'/api/usage':{status:200,body:{...usage,items:[]}}}};
 await call('Fetch.enable',{patterns:[{urlPattern:'*/api/metrics?*'},{urlPattern:'*/api/usage?*'}]});
 await evaluate("navigate('/resources?group=cpu&range=1h')");await waitFor("document.querySelector('#view').textContent.includes('아직 기록이 없습니다. 1분마다 쌓입니다') && document.querySelector('#view').textContent.includes('아직 표본이 없습니다')");
 await call('Fetch.disable');override=null;
 await evaluate("navigate('/resources?group=invalid&range=bad')");await waitFor("document.querySelector('#view').textContent.includes('요청 값이 올바르지 않습니다') && document.querySelector('#view').textContent.includes('기본값(24시간·CPU)으로 보기')");
 await evaluate(`navigate(${JSON.stringify('/resources/'+usage.items[0].bucketId+'?range=bad')})`);await waitFor("document.querySelector('#view').textContent.includes('요청 값이 올바르지 않습니다') && document.querySelector('#view').textContent.includes('자원 순위로')");
 const normalDisk={...diskApi,usage:{...diskApi.usage,usedPct:37,usedBytes:37e9,totalBytes:100e9,availBytes:57*1073741824,level:'ok'},forecast:{...diskApi.forecast,status:'ok',eta90At:new Date(Date.now()+62*86400000).toISOString(),growthBytesPerDay:1e9,level:'ok'},cleanup:{...diskApi.cleanup,lastApplied:{at:new Date().toISOString(),freedBytes:1073741824,worktreesRemovedCount:2,categories:{tmp:{count:3,bytes:1024}}}},breakdown:{consistent:true,categories:[{category:'workspace',label:'작업공간',bytes:20,pct:50,measuredAt:new Date().toISOString(),top:[]}]}};
 override={status:200,body:normalDisk};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/disk'}]});await evaluate("navigate('/disk')");
 await waitFor("document.querySelector('#view').textContent.includes('37.0%') && document.querySelector('#view').textContent.includes('여유 57.0GB') && document.querySelector('#view').textContent.includes('약 62일 뒤') && document.querySelector('#view meter') && document.querySelector('#view').textContent.includes('마지막 실제 정리') && document.querySelector('#view').textContent.includes('작업공간 2개')");
 await call('Fetch.disable');override=null;
 const forecastExample={...diskApi,forecast:{...diskApi.forecast,status:'ok',eta90At:new Date(Date.now()+62*86400000).toISOString(),growthBytesPerDay:1000000000,level:'ok'}};
 override={status:200,body:forecastExample};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/disk'}]});
 await evaluate("navigate('/disk')");await waitFor("document.querySelector('#view').textContent.includes('약 62일 뒤') && document.querySelector('#view').textContent.includes('무엇이 쓰고 있나')");
 override={status:200,body:{...forecastExample,forecast:{...forecastExample.forecast,status:'not_growing',eta90At:null},breakdown:{consistent:false,categories:[{category:'workspace',label:'작업공간',bytes:null,pct:null,measuredAt:null,top:[]}]}}};
 await evaluate('render()');await waitFor("document.querySelector('#view').textContent.includes('지난 7일 늘지 않음') && document.querySelector('#view').textContent.includes('무엇이 쓰고 있나') && document.querySelector('#view').textContent.includes('측정 전') && document.querySelector('#view').textContent.includes('측정 시각이 달라 합이 맞지 않습니다')");
 await call('Fetch.disable');override=null;
 const hourlyMetric={...resourceApi,range:'90d',resolution:'1h',aggregate:'hourly',series:[{...resourceApi.series[0],t:[new Date(Date.now()-7200000).toISOString(),new Date(Date.now()-3600000).toISOString(),new Date().toISOString()],v:[10,null,30],vMax:[15,null,35]}]};
 override={byUrl:{'/api/metrics':{status:200,body:hourlyMetric},'/api/usage':{status:200,body:usage}}};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/metrics?*'},{urlPattern:'*/api/usage?*'}]});
 await evaluate("navigate('/resources?group=cpu&range=90d')");await waitFor("document.querySelector('#view').textContent.includes('파랑 평균 · 보라 최대') && document.querySelector('#view').textContent.includes('기록 없음') && document.querySelector('#view .resource-row')");
 await evaluate("(()=>{const svg=document.querySelector('#view .chart svg[data-chart-pick]'),r=svg.getBoundingClientRect();svg.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,clientX:r.left+1,clientY:r.top+1}))})()");
 await waitFor("document.querySelector('#view .chart output')?.textContent.includes('10.0')");
 const completeMinute={...resourceApi,range:'1h',resolution:'1m',series:[{...resourceApi.series[0],t:[new Date(Date.now()-60000).toISOString(),new Date().toISOString()],v:[10,30]}]};
 override={byUrl:{'/api/metrics':{status:200,body:completeMinute},'/api/usage':{status:200,body:usage}}};await evaluate("navigate('/resources?group=cpu&range=1h')");
 await waitFor("document.querySelector('#view .chart svg polyline') && !document.querySelector('#view .chart svg rect') && document.querySelector('#view .resource-row')");
 await call('Fetch.disable');override=null;
 const exampleRank={...usage,range:'1h',sort:'cpu',items:[{...usage.items[0],bucketId:1,label:'실장님',projectName:'서울 프로젝트',cpuPctAvg:40,rssBytesAvg:100,rssBytesMax:100},{...usage.items[0],bucketId:2,kind:'system',label:'시스템',cpuPctAvg:10,rssBytesAvg:100,rssBytesMax:100},{...usage.items[0],bucketId:3,kind:'orca_common',label:'Orca 공통',cpuPctAvg:5,rssBytesAvg:100,rssBytesMax:100},{...usage.items[0],bucketId:4,kind:'collector',label:'수집기',cpuPctAvg:1,rssBytesAvg:100,rssBytesMax:100}]};
 override={status:200,body:exampleRank};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/usage?*'}]});
 await evaluate("navigate('/resources?group=cpu&range=1h')");await waitFor("document.querySelector('#view a.row')?.textContent.includes('실장님') && document.querySelector('#view a.row').textContent.includes('40.0%') && document.querySelector('#view a.row').textContent.includes('서울 프로젝트')");
 await waitFor("['시스템','Orca 공통','수집기'].every(x=>document.querySelector('#view').textContent.includes(x))");
 await call('Fetch.disable');override=null;
 const removedFixture=await (await fetch(url+'/api/usage/'+usage.items[0].bucketId+'?range=1h')).json();
 override={byUrl:{['/api/usage/'+usage.items[0].bucketId]:{status:200,body:{...removedFixture,bucket:{...removedFixture.bucket,removedAt:new Date().toISOString(),workspaceId:null}}},'/api/usage':{status:200,body:{...usage,items:[{...usage.items[0],label:'사라진 작업공간',removedAt:new Date().toISOString()}]}}}};
 await call('Fetch.enable',{patterns:[{urlPattern:'*/api/usage*'}]});await evaluate("navigate('/resources?group=cpu&range=1h')");await waitFor("document.querySelector('#view .resource-row')?.textContent.includes('사라진 작업공간')");
 await clickHref('#bucket/'+usage.items[0].bucketId);await waitFor("document.querySelector('#view h1')?.textContent.includes('사라짐')");await call('Fetch.disable');override=null;
 const exampleDetail={...detail,footprintBytes:1324,bots:[{botId:browseBot.botId,name:browseBot.name}],paths:[{kind:'workspace',label:'현재 작업공간',path:'~/work',workspaceId:work.workspaceId,archived:false,bytes:100,newestChangeAt:null,status:'ok',measuredAt:null},{kind:'workspace',label:'보관 작업공간',path:'~/archive',workspaceId:work.workspaceId,archived:true,bytes:100,newestChangeAt:null,status:'ok',measuredAt:null},{kind:'bare_repo',label:'repository.git',path:'~/repository.git',workspaceId:null,archived:false,bytes:100,newestChangeAt:null,status:'ok',measuredAt:null},{kind:'claude_sessions',label:'대화 기록',path:'~/.claude/projects/example',workspaceId:null,archived:false,bytes:1024,newestChangeAt:null,status:'ok',measuredAt:null}]};
 override={status:200,body:exampleDetail};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/projects/'+encodeURIComponent(project.repoId)}]});
 await evaluate(`navigate(${JSON.stringify('/projects/'+encodeURIComponent(project.repoId))})`);
 await waitFor("document.querySelector('#view').textContent.includes('Claude 세션 기록') && document.querySelector('#view').textContent.includes('크기만 보입니다') && document.querySelector('#view').textContent.includes('풋프린트 1.3KB') && document.querySelector('#view').textContent.includes('봇 홈 크기는 풋프린트 합계에 포함하지 않습니다')");
 await waitFor(`Array.from(document.querySelectorAll('#view a')).some(a=>a.textContent.includes(${JSON.stringify(browseBot.name)}))`);
 if(await evaluate("Array.from(document.querySelectorAll('#view a')).some(a=>a.textContent.includes('대화 기록'))"))throw Error('session history became browsable');
 await waitFor("document.querySelector('#view').textContent.includes('repository.git') && document.querySelector('#view').textContent.includes('현재 작업공간')");
 await evaluate("document.querySelector('#view details summary').click()");await waitFor("document.querySelector('#view details[open]')?.textContent.includes('보관 작업공간')");
 await evaluate("document.querySelector('#view details[open] a').click()");await waitFor("location.pathname.startsWith('/browse/') && document.querySelector('#view h1')!==null");
 await call('Fetch.disable');override=null;
 const measuringDetail={...exampleDetail,project:{...exampleDetail.project,removedAt:new Date().toISOString()},paths:[{...exampleDetail.paths[0],status:'pending',bytes:null},{...exampleDetail.paths[1],archived:false,status:'partial',measuredAt:new Date(Date.now()-5*60000).toISOString()}]};
 override={status:200,body:measuringDetail};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/projects/'+encodeURIComponent(project.repoId)}]});
 await evaluate(`navigate(${JSON.stringify('/projects/'+encodeURIComponent(project.repoId))})`);await waitFor("document.querySelector('#view h1')?.textContent.includes('Orca 목록에서 사라짐') && document.querySelector('#view').textContent.includes('측정 전') && document.querySelector('#view').textContent.includes('일부만 측정') && document.querySelector('#view').textContent.includes('5분 전')");
 override={status:404,body:{...problem(404,'없음'),code:'not_found'}};await evaluate(`navigate(${JSON.stringify('/projects/'+encodeURIComponent(project.repoId))})`);await waitFor("document.querySelector('#view').textContent.includes('이 항목은 더 이상 없습니다') && document.querySelector('#view').textContent.includes('프로젝트 목록으로')");
 override={status:400,body:{...problem(400,'요청 값이 올바르지 않습니다'),code:'invalid_param'}};await evaluate(`navigate(${JSON.stringify('/projects/'+encodeURIComponent(project.repoId))})`);await waitFor("document.querySelector('#view').textContent.includes('요청 값이 올바르지 않습니다') && document.querySelector('#view').textContent.includes('프로젝트 목록으로')");
 await call('Fetch.disable');override=null;

 const latest=Date.now(),history=[3,2,1].map((n,i)=>({name:'기록 '+n,ruleId:'cpu_busy_pct',level:'warning',openedAt:new Date(latest-(i+1)*60000).toISOString(),resolvedAt:new Date(latest-(i+1)*60000+1000).toISOString(),lastValue:70,threshold:85,peakValue:90}));
 override={status:200,body:{open:[],closed:history,total:3}};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/alerts?*'}]});
 await evaluate("navigate('/alerts')");await waitFor("document.querySelectorAll('#view .panel')[1]?.querySelectorAll('a.row').length===3 && document.querySelector('#view').textContent.includes('지금 열린 경고 없음')");
 const names=await evaluate("Array.from(document.querySelectorAll('#view .panel')[1].querySelectorAll('a.row')).map(e=>e.firstElementChild.textContent)");
 if(names.join(',')!=='기록 3,기록 2,기록 1')throw Error('alert history is not shown in API order');
 await clickHref('#resources/cpu/1h');await waitFor("location.pathname==='/resources' && location.search.includes('group=cpu') && location.search.includes('range=1h')");
 await call('Fetch.disable');override=null;
 const beforeStatus=(await (await fetch(url+'/api/summary')).json()).status;
 override={status:200,body:{checkedAt:new Date().toISOString(),items:[{scope:'system',unit:'example-failed.service',failedSince:new Date().toISOString()}]}};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/services/failed'}]});
 await evaluate("navigate('/alerts')");await waitFor("Array.from(document.querySelectorAll('#view .row')).some(e=>e.textContent.includes('example-failed.service') && e.textContent.includes('실패') && e.textContent.includes('분 전')) && document.querySelector('#view').textContent.includes('실패한 서비스 1개 · 경고는 열지 않음')");
 if((await (await fetch(url+'/api/summary')).json()).status!==beforeStatus)throw Error('failed service changed overall status');
 await call('Fetch.disable');override=null;
 const normalCollector={...collectorApi,self:{...collectorApi.self,cpuPctAvg1h:.6,rssBytes:48*1048576},jobs:collectorApi.jobs.map(x=>({...x,lastOkAt:new Date().toISOString(),lastErrorAt:null,lastErrorCode:null}))};
 override={status:200,body:normalCollector};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/collector'}]});
 await evaluate("navigate('/collector')");await waitFor("document.querySelector('#view').textContent.includes('CPU 0.6%') && document.querySelector('#view').textContent.includes('메모리 48.0MB') && document.querySelector('#view').textContent.includes('CPU 2% · 메모리 150MB') && document.querySelectorAll('#view .row').length===10 && Array.from(document.querySelectorAll('#view .row')).every(e=>e.textContent.includes('정상'))");
 await call('Fetch.disable');override=null;
 const collectorExample={...collectorApi,jobs:collectorApi.jobs.map(x=>x.job==='catalog'?{...x,lastOkAt:new Date(latest-3600000).toISOString(),lastErrorAt:new Date().toISOString(),lastErrorCode:'orca_cli_failed'}:x)};
 override={status:200,body:collectorExample};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/collector'}]});
 await evaluate("navigate('/collector')");await waitFor("Array.from(document.querySelectorAll('#view .row')).some(e=>e.textContent.includes('Orca 목록 읽기 실패') && e.textContent.includes('마지막 성공') && e.textContent.includes('60분 전') && e.textContent.includes('오류 ') && e.textContent.includes('0분 전'))");
 await call('Fetch.disable');override=null;
 const bucketFixture=await (await fetch(url+'/api/usage/'+usage.items[0].bucketId+'?range=1h')).json(),bucketUrl='/resources/'+usage.items[0].bucketId,bucketPattern='*/api/usage/'+usage.items[0].bucketId+'?*';
 const normalBucket={...bucketFixture,bucket:{...bucketFixture.bucket,label:'시험 자원',projectName:'시험 프로젝트',workspaceId:work.workspaceId,path:work.path,removedAt:null},series:bucketFixture.series.map(x=>({...x,t:[new Date(Date.now()-60000).toISOString(),new Date().toISOString()],v:[10,20]}))};
 override={status:200,body:normalBucket};await call('Fetch.enable',{patterns:[{urlPattern:bucketPattern}]});await evaluate(`navigate(${JSON.stringify(bucketUrl)})`);
 await waitFor("document.querySelector('#view h1')?.textContent.includes('시험 자원') && document.querySelector('#view').textContent.includes('시험 프로젝트') && document.querySelectorAll('#view .chart svg').length===2");
 await clickHref('#browse/'+encodeURIComponent(work.workspaceId));await waitFor("location.pathname.startsWith('/browse/') && document.querySelector('#view h1')!==null");
 await call('Fetch.disable');override=null;
 override={status:200,body:{...bucketFixture,bucket:{...bucketFixture.bucket,removedAt:new Date().toISOString(),workspaceId:null}}};await call('Fetch.enable',{patterns:[{urlPattern:bucketPattern}]});
 await evaluate(`navigate(${JSON.stringify(bucketUrl)})`);await waitFor("document.querySelector('#view h1')?.textContent.includes('사라짐')");
 if(await evaluate("Array.from(document.querySelectorAll('#view a')).some(a=>a.getAttribute('href')?.startsWith('/browse/'))"))throw Error('removed bucket still links to browsing');
 override={status:200,body:{...bucketFixture,series:bucketFixture.series.map(x=>({...x,v:x.v.map(()=>null)}))}};await evaluate('render()');await waitFor("document.querySelector('#view').textContent.includes('이 기간에는 기록이 없습니다')");
 override={status:404,body:{...problem(404,'없음'),code:'not_found'}};await evaluate(`navigate(${JSON.stringify(bucketUrl)})`);await waitFor("document.querySelector('#view').textContent.includes('이 항목은 더 이상 없습니다') && document.querySelector('#view').textContent.includes('자원 순위로')");
 override={status:400,body:{...problem(400,'요청 값이 올바르지 않습니다'),code:'invalid_param'}};await evaluate(`navigate(${JSON.stringify(bucketUrl)})`);await waitFor("document.querySelector('#view').textContent.includes('요청 값이 올바르지 않습니다')");
 await call('Fetch.disable');override=null;
 const openExample={name:'열린 CPU 경고',ruleId:'cpu_busy_pct',level:'warning',openedAt:new Date().toISOString(),lastValue:87,threshold:85,peakValue:90};
 override={byUrl:{'/api/alerts':{status:200,body:{open:[openExample],closed:history,total:4}},'/api/services/failed':{status:200,body:{checkedAt:new Date().toISOString(),items:[{scope:'system',unit:'example-failed.service',failedSince:new Date().toISOString()}]}}}};
 await call('Fetch.enable',{patterns:[{urlPattern:'*/api/alerts?*'},{urlPattern:'*/api/services/failed'}]});await evaluate("navigate('/alerts')");
 await waitFor("document.querySelector('#view').textContent.includes('열린 경고 1개') && document.querySelector('#view').textContent.includes('열린 CPU 경고') && document.querySelector('#view').textContent.includes('87.0 / 기준 85.0') && document.querySelector('#view').textContent.includes('실패한 서비스 1개 · 경고는 열지 않음') && document.querySelector('#view').textContent.includes('기록 3') && document.querySelector('#view').textContent.includes('최고 90.0')");
 if(!await evaluate("Array.from(document.querySelectorAll('#view .row')).some(e=>e.textContent.includes('열린 CPU 경고') && e.textContent.includes('주의') && e.textContent.includes('0분 전') && e.textContent.includes('현재 87.0 / 기준 85.0')) && Array.from(document.querySelectorAll('#view .row')).some(e=>e.textContent.includes('기록 3') && e.textContent.includes('→') && e.textContent.includes('최고 90.0 / 기준 85.0'))"))throw Error('alert times or levels missing');
 override={byUrl:{'/api/alerts':{status:200,body:{open:[],closed:[],total:0}},'/api/services/failed':{status:200,body:{checkedAt:new Date().toISOString(),items:[]}}}};await evaluate('render()');
 await waitFor("document.querySelector('#view').textContent.includes('지금 열린 경고 없음') && document.querySelector('#view').textContent.includes('지난 90일 경고 없음') && document.querySelector('#view').textContent.includes('실패한 서비스 없음')");
 await call('Fetch.disable');override=null;
 const oldServiceTime=new Date(Date.now()-11*60000).toISOString();
 override={status:200,body:{checkedAt:oldServiceTime,items:[]}};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/services/failed'}]});
 await evaluate("navigate('/alerts')");await waitFor("document.querySelector('#view').textContent.includes('오래된 확인') && document.querySelector('#view').textContent.includes('11분 전') && document.querySelector('#view').textContent.includes('실패한 서비스 없음')");
 await call('Fetch.disable');override={status:400,body:{...problem(400,'입력 오류'),code:'invalid_param'}};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/alerts?*'}]});
 await evaluate("navigate('/alerts')");await waitFor("document.querySelector('#view').textContent.includes('요청 값이 올바르지 않습니다') && document.querySelector('#view').textContent.includes('기본값으로 보기')");
 await call('Fetch.disable');override=null;
 for(const [route,endpoint] of [['/resources?group=cpu&range=24h','/api/metrics'],['/alerts','/api/services/failed']]){
  await evaluate(`navigate(${JSON.stringify(route)})`);await waitFor("document.querySelector('#view h1')!==null");
  override={status:421,body:{...problem(421,'이 주소로는 열 수 없습니다'),code:'misdirected_host'}};await call('Fetch.enable',{patterns:[{urlPattern:'*'+endpoint+'*'}]});
  await evaluate('render(true)');await waitFor("document.querySelector('#view .msg')?.textContent.includes('orca-seoul.tail59da22.ts.net:8790')");await call('Fetch.disable');override=null;
 }
 const browseFixture=await (await fetch(url+'/api/browse/'+encodeURIComponent(work.workspaceId)+'?path=')).json();
 const browsePattern='*/api/browse/'+encodeURIComponent(work.workspaceId)+'*';
 override={status:200,body:{...browseFixture,entries:[],truncated:false}};await call('Fetch.enable',{patterns:[{urlPattern:browsePattern}]});
 await evaluate(`navigate(${JSON.stringify('/browse/'+encodeURIComponent(work.workspaceId)+'?path=empty')})`);await waitFor("document.querySelector('#view').textContent.includes('빈 폴더입니다')");
 override={status:200,body:{...browseFixture,entries:[],truncated:true}};await evaluate('render()');await waitFor("document.querySelector('#view').textContent.includes('항목이 많아 앞 2,000개만 보입니다')");
 override={status:404,body:{...problem(404,'열 수 없는 경로입니다'),code:'path_unavailable'}};await evaluate(`navigate(${JSON.stringify('/browse/'+encodeURIComponent(work.workspaceId)+'?path=missing')})`);
 await waitFor("document.querySelector('#view').textContent.includes('열 수 없는 경로입니다') && Array.from(document.querySelectorAll('#view a')).some(a=>a.textContent==='상위 폴더로')");
 override={status:400,body:{...problem(400,'요청 값이 올바르지 않습니다'),code:'invalid_param'}};await evaluate(`navigate(${JSON.stringify('/browse/'+encodeURIComponent(work.workspaceId)+'?path=..%2Finvalid')})`);
 await waitFor(`document.querySelector('#view').textContent.includes('요청 값이 올바르지 않습니다') && Array.from(document.querySelectorAll('#view a')).some(a=>a.textContent==='루트로' && a.getAttribute('href')===${JSON.stringify('/browse/'+encodeURIComponent(work.workspaceId))})`);
 await call('Fetch.disable');override=null;
 const previewPattern='*/api/preview/'+encodeURIComponent(work.workspaceId)+'*',fileRoute='/file/'+encodeURIComponent(work.workspaceId)+'?path=example';
 const previewBase={...previewApi,name:'example',relPath:'example',modifiedAt:new Date().toISOString()};
 override={status:200,body:{...previewBase,kind:'none',reason:'too_large',bytes:2097152}};await call('Fetch.enable',{patterns:[{urlPattern:previewPattern}]});
 await evaluate(`navigate(${JSON.stringify(fileRoute)})`);await waitFor("document.querySelector('#view').textContent.includes('1MB가 넘어 내용을 보이지 않음') && document.querySelector('#view').textContent.includes('2.0MB') && document.querySelector('#view').textContent.includes('0분 전') && !document.querySelector('#view .code,#view img')");
 if(await evaluate("!!document.querySelector('#view a[download]') || Array.from(document.querySelectorAll('#view button,#view a')).some(e=>/삭제|저장|내려받기/.test(e.textContent))"))throw Error('large-file view exposes a write or download action');
 override={status:200,body:{...previewBase,kind:'none',reason:'binary',bytes:42}};await evaluate('render()');await waitFor("document.querySelector('#view').textContent.includes('텍스트·이미지가 아니어서')");
 override={status:200,body:{...previewBase,kind:'image',imageUrl:'/api/image/'+encodeURIComponent(work.workspaceId)+'?path=missing-image.png'}};await evaluate('render()');await waitFor("document.querySelector('#view').textContent.includes('이미지를 보일 수 없습니다')");
 override={status:404,body:{...problem(404,'열 수 없는 경로입니다'),code:'path_unavailable'}};await evaluate(`navigate(${JSON.stringify(fileRoute)})`);await waitFor("document.querySelector('#view').textContent.includes('열 수 없는 경로입니다') && document.querySelector('#view a')");
 override={status:400,body:{...problem(400,'요청 값이 올바르지 않습니다'),code:'invalid_param'}};await evaluate(`navigate(${JSON.stringify(fileRoute)})`);await waitFor("document.querySelector('#view').textContent.includes('요청 값이 올바르지 않습니다')");
 await call('Fetch.disable');override=null;
 const unassigned=[{label:'item202-history',path:'~/history',bytes:100,status:'ok'},{label:'chat-scratch',path:'~/.config/orca/chat-scratch',bytes:200,status:'ok'}];
 override={status:200,body:{...projects,catalogAsOf:new Date(Date.now()-11*60000).toISOString(),unattributed:{...projects.unattributed,items:unassigned}}};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/projects'}]});
 await evaluate("navigate('/projects')");await waitFor("document.querySelector('#view').textContent.includes('item202-history') && document.querySelector('#view').textContent.includes('chat-scratch') && document.querySelector('#view').textContent.includes('100B') && document.querySelector('#view').textContent.includes('200B') && document.querySelector('#view').textContent.includes('11분 전 기준')");
 if(await evaluate("Array.from(document.querySelectorAll('#view a')).some(a=>a.textContent.includes('chat-scratch'))"))throw Error('unassigned history became browsable');
 await call('Fetch.disable');override=null;
 const exampleProjects={...projects,items:[{...project,name:'큰 프로젝트',footprintBytes:2000,botNames:['담당 봇']},{...project,repoId:'second',name:'작은 프로젝트',footprintBytes:1000,botNames:[]}]};
 override={byUrl:{'/api/projects':{status:200,body:exampleProjects},'/api/bots':{status:200,body:{...bots,items:[{...browseBot,name:'연결된 봇',linkedProject:{repoId:project.repoId,name:'큰 프로젝트'}},{...browseBot,botId:'unlinked',name:'연결 없는 봇',linkedProject:null},{...browseBot,botId:'no-home',name:'홈 없는 봇',homeWorkspaceId:null}]}}}};
 await call('Fetch.enable',{patterns:[{urlPattern:'*/api/projects'},{urlPattern:'*/api/bots'}]});await evaluate("navigate('/projects')");await waitFor("document.querySelectorAll('#view .project-row').length===2 && document.querySelector('#view .project-row').textContent.includes('큰 프로젝트') && document.querySelector('#view .project-row').textContent.includes('담당 봇')");
 const orderedProjects=await evaluate("Array.from(document.querySelectorAll('#view .project-row')).map(e=>e.querySelector('.project-name').textContent)");if(orderedProjects.join(',')!=='큰 프로젝트,작은 프로젝트')throw Error('project list order changed');
 await evaluate("navigate('/projects?view=bots')");await waitFor("document.querySelector('#view').textContent.includes('연결된 봇') && document.querySelector('#view').textContent.includes('연결 없는 봇') && document.querySelector('#view').textContent.includes('연결 안 됨')");
 if(!await evaluate("Array.from(document.querySelectorAll('#view .row')).some(r=>r.textContent.includes('홈 없는 봇') && r.tagName==='DIV' && r.textContent.includes('홈 경로 없음'))"))throw Error('bot without home exposes a broken link');
 if(!await evaluate("Array.from(document.querySelectorAll('#view .row')).some(r=>r.textContent.includes('연결 없는 봇') && r.querySelector('.meta') && getComputedStyle(r.querySelector('.meta')).color!==getComputedStyle(r).color)"))throw Error('unlinked bot is not muted');
 await call('Fetch.disable');override=null;
 override={status:200,body:{...projects,items:[{...project,botNames:['담당 봇']}]}};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/projects'}]});
 await evaluate("navigate('/projects')");await waitFor("document.querySelector('#view a.row')?.textContent.includes('봇 담당 봇')");
 await call('Fetch.disable');override=null;
 override={status:200,body:{...projects,items:[]}};await call('Fetch.enable',{patterns:[{urlPattern:'*/api/projects'}]});
 await evaluate("navigate('/projects')");await waitFor("document.querySelector('#view').textContent.includes('아직 프로젝트 목록이 없습니다. 5분마다 Orca에서 읽습니다')");
 await call('Fetch.disable');override=null;
 const overflow=await evaluate('document.documentElement.scrollWidth>document.documentElement.clientWidth');if(overflow)throw Error('horizontal page overflow');
 console.log('PASS: 10 screen types, real host sample, 393 and 1366 CSS pixels, desktop overflow');ws.close();
} finally {
 if(browser){browser.kill('SIGTERM');await Promise.race([new Promise(r=>browser.once('exit',r)),delay(5000)]);if(browser.exitCode===null)browser.kill('SIGKILL')}
 app.kill('SIGTERM');await Promise.race([new Promise(r=>app.once('exit',r)),delay(12000)]);if(app.exitCode===null)app.kill('SIGKILL');
 rmSync(dir,{recursive:true,force:true});
}
