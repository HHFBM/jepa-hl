const $=s=>document.getElementById(s),q=s=>Array.from(document.querySelectorAll(s));
const d=JSON.parse($('json').textContent);$('json').remove();
const tasks={jepa:'拼出 JEPA',push:'受扰恢复',pen:'双笔入杯',cube:'魔方转面',airpods:'耳机入盒'};
const labels={seed:'起点',first:'第一轮',final:'最终版'};
const pct=(w,n)=>(w*100/n).toFixed(1)+'%',sum=x=>Object.values(x).reduce((a,b)=>a+b,0);
const name=k=>labels[k]||'候选 '+k;
const esc=t=>String(t).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const fmt=t=>Math.floor(t/60)+':'+String(Math.floor(t)%60).padStart(2,'0')+'.'+(Math.floor(t*10)%10);
const press=(b,v)=>b.setAttribute('aria-pressed',String(v));
const selectIds=['seed','first','final',...'WXYZRSTU'];
let part=0,picked='W',mode='changes',clip,clock=0,rate=2,duration=0,running=false,live=false,last=0;
const finals=d.stages[2]?.results;
const pairwin=(seed,final,t)=>seed.wins[t]+final.improved[t]-final.lost[t];
$('total').textContent=finals?finals.final.total.toLocaleString('en-US')+' / 5,000':'待封存测试';
$('route').innerHTML=d.stages.map((stage,i)=>{
 let v=stage.results[stage.selected],pre=i===2?stage.results.seed:stage.results.parent;
 let text=pre.total+' → '+v.total;
 if(i===2)text=pre.total+' → '+(pre.total+sum(v.improved)-sum(v.lost));
 return '<button data-stage="'+i+'"><span><small>'+['01 / 第一轮','02 / 第二轮','03 / 最终测试'][i]+'</small><b>'+['校正色偏','改进腕部判断','新场景配对'][i]+'</b></span><em>'+text+' <small style="display:inline">/ '+pre.n*5+'</small></em></button>'
}).join('');
function setRun(v){
 running=v;last=performance.now();$('go').textContent=v?'Ⅱ':'▶';
 $('go').setAttribute('aria-label',v?'暂停':'播放');
 if(v&&clock>=duration)move(0)
}
function move(s){
 clock=Math.min(duration,Math.max(0,s));$('time').textContent=fmt(clock);$('range').value=clock;
 for(let k of ['a','b']){
  const r=clip[k],id=clock*20>=r.steps+1?r.frames.length-1:Math.min(r.frames.length-2,Math.floor(clock*20/r.step));
  const img=$(k==='a'?'leftImg':'rightImg');
  if(img.dataset.i!==String(id)){img.src='data:image/jpeg;base64,'+r.frames[id];img.dataset.i=id}
 }
}
function frame(now){if(running){move(clock+Math.max(0,now-last)*rate/1000);if(clock>=duration)setRun(false)}last=now;requestAnimationFrame(frame)}
function showClip(c,online=false){
 setRun(false);clip=c;
 const title=r=>'<b>'+name(r.who)+'</b><em class="'+(r.passed?'green':'fail')+'">'+(r.passed?'通过':'未通过')+' · '+(r.steps/20).toFixed(1)+' s</em>';
 $('leftHead').innerHTML=title(c.a);$('rightHead').innerHTML=title(c.b);
 $('leftImg').dataset.i=$('rightImg').dataset.i='-1';
 $('replaytitle').textContent=tasks[c.task]+' · '+(online?'新场景':part===2?'封存样本':'开发样本');
 duration=(Math.max(c.a.steps,c.b.steps)+21)/20;$('range').max=duration;$('length').textContent=fmt(duration);
 $('seed').textContent='种子 '+c.seed+'　RGB × '+c.gain.join(' / ');
 const explain=c.a.at>=0?'计划在第 '+(c.a.at/20).toFixed(2)+' 秒推动 '+c.a.pushed+'。':'相同的摆放和相机增益。';
 $('story').textContent=online?explain+'两份策略分别运行一次。画面每 5 个控制步采集一次，先结束的一侧停在终态。':[
  '同一组曝光和色偏下，原策略依赖绝对亮度，未能摆齐。W 先分别校正 RGB 三通道，再按颜色差区分字母。',
  '相同的偏亮画面。W 对 J 连续误判，三次退回后停止。U 会记住刚退回的目标，重拍后避免重复误退。'+(c.b.passed?'最终版通过了这一例。':'最终版也未通过这一例。'),
  '封存清单中第 2 个受扰场景。'+explain+'左侧与右侧接收相同的初始图像。'
 ][part];
 move(0);setRun(!window.matchMedia('(prefers-reduced-motion: reduce)').matches)
}
function table(head,rows){
 return '<table class="table"><thead><tr>'+head.map(c=>'<th>'+c+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
}
function review(){
 const current=d.stages[part],scores=current.results,final=part===2;
 const key=final?'final':picked,entry=d.menus[key],r=scores[key],previous=final?scores.seed:scores.parent;
 const old=part===1?'第一轮':'起点';
 const paired=previous.n*5,im=sum(r.improved),loss=sum(r.lost);
 $('picked').textContent=final?'起点与最终版 · 500 次配对':'候选 '+key+' · '+(key===current.selected?'入选':'未入选');
 q('[data-k]').forEach(b=>press(b,b.dataset.k===mode));
 q('[data-version]').forEach(b=>press(b,b.dataset.version===key));
 $('explain').innerHTML='<strong>'+old+' → '+name(key)+'　'+(final?'配对样本':'同批开发场景')+'</strong><p>共 '+paired+' 次。由失败改为成功 <b class="green">'+im+'</b> 次，由成功变成失败 <b class="fail">'+loss+'</b> 次。'+(final?'最终版另有未配对的 4,500 次。':'先比最弱一项，再比总通过数，仍持平时选择较短源码。')+'</p>';
 const head='<p>'+r.bytes.toLocaleString('en-US')+' 字节原始 Python · <code>'+r.sha256.slice(0,16)+'</code>　<a href="#" id="saveOne">下载此版本 ↓</a></p>';
 let html='';
 if(mode==='score'){
  html=table(['任务',old,name(key),'改对','改错'],Object.keys(tasks).map(t=>[tasks[t],previous.wins[t]+'/'+previous.n,pairwin(previous,r,t)+'/'+previous.n,r.improved[t],r.lost[t]]));
  if(final)html+='<p style="margin-top:14px">下表包含最终版全部测试。按任务各 200 次原始画面、800 次随机增益画面分层抽取，普通和受扰拼字共用初始布局。</p>'+table(['任务','原始画面','增益变化','总通过率'],Object.keys(tasks).map(t=>[tasks[t],r.clean[t]+'/200',r.shifted[t]+'/800',pct(r.wins[t],1000)]))
 }else if(mode==='changes'){
  const diff=final?d.menus[d.stages[0].selected].diff.concat(['@@ 第二轮 @@'],d.menus[d.stages[1].selected].diff):entry.diff;
  html='<p>下方按 Python 语法树展开，再与起点逐行对比。红色为删除，绿色为新增。'+(final?'两轮修改按顺序列出。':'')+'</p><pre>'+diff.map(l=>'<span class="'+(l.startsWith('+')?'add':l.startsWith('-')?'remove':'')+'">'+esc(l)+'</span>').join('')+'</pre>'
 }else{
  html=(final?[d.stages[0].selected,d.stages[1].selected]:[key]).map(s=>{
   const p=d.menus[s];return '<h3>会话 '+s+' · 开发笔记</h3><div class="notes">'+esc(p.freeze)+'</div><details><summary>查看原始假说</summary><div class="notes">'+esc(p.ideas)+'</div></details><details><summary>查看 '+p.tests.length+' 次开发评测</summary>'+table(['版本','通过数','源码校验值'],p.tests.map(([tag,w,n,h])=>[esc(tag),w+' / '+n,h]))+'</details>'
  }).join('')
 }
 $('inspector').innerHTML=(key==='U'?'<p><b>为什么选 U？</b>　难例复测从 5/10 到 10/10。新一批 200 次开发场景中所有版本打平，U 按源码字节数胜出。</p>':key==='W'?'<p><b>为什么选 W？</b>　按整张图的峰值校正，短测通过 18/20。按三个通道各自的峰值校正，通过 20/20。独立开发排名比较了四个提交版。</p>':'')+head+html;
 $('saveOne').onclick=e=>{e.preventDefault();save(key)}
}
function show(i){
 part=i;let stage=d.stages[i],scores=stage.results,final=i===2;picked=stage.selected;mode=final?'score':'changes';
 q('[data-stage]').forEach(b=>press(b,+b.dataset.stage===i));
 $('rtitle').textContent=final?'封存测试':'候选排名';
 $('n').textContent=final?'各 1,000 次':'各 '+scores.parent.n*5+' 次 · 点击查看修改';
 if(final){
  const r=scores.final;
  $('scores').innerHTML=table(['任务','通过 / 总数','成功率'],Object.keys(tasks).map(t=>[tasks[t],r.wins[t]+' / 1,000','<b class="green">'+pct(r.wins[t],r.n)+'</b>']))
 }else{
  $('scores').innerHTML=Object.keys(scores).sort((a,b)=>scores[b].minimum-scores[a].minimum||scores[b].total-scores[a].total||scores[a].bytes-scores[b].bytes).map(k=>{
    const r=scores[k],win=k===stage.selected,init=k==='parent';
    return '<button class="row '+(win?'win':'')+'" data-version="'+k+'"><b>'+(init?(i===0?'起点':'上一轮入选'):'会话 '+k)+(win?'<mark>入选</mark>':'')+'</b><em>'+r.total+' / '+r.n*5+'</em><i><u style="width:'+pct(r.total,r.n*5)+'"></u></i><small>'+r.bytes+' B</small></button>'
  }).join('');
  q('[data-version]').forEach(b=>b.onclick=()=>{if(b.dataset.version==='parent'){save(part?'first':'seed');return}picked=b.dataset.version;review()});
  const base=document.querySelector('[data-version=parent]');base.title='下载本轮起点源码';base.querySelector('b').textContent+=' ↓'
 }
 showClip(d.clips[i]);review()
}
function save(k){
 const a=document.createElement('a');
 const blob=new Blob([d.menus[k].code],{type:'text/plain;charset=utf-8'});
 a.href=URL.createObjectURL(blob);a.download='policy_'+k+'.py';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),6000)
}
function modal(title,html){setRun(false);$('content').innerHTML=html;$('modalTitle').textContent=title;$('modal').showModal()}
$('close').onclick=()=>$('modal').close();
$('help').onclick=()=>modal('这次 HL 实验是怎样做的',`
<h3>编程会话修改策略，仿真给出反馈</h3>
<p>从已能在标准画面上完成五项任务的 4,955 字节程序出发，第一轮 W、X、Y、Z 分别写下假说，试跑不同的程序，保留失败结果并交付一个版本。第二轮 R、S、T、U 从 W 的同一份代码继续，拿到了上轮失误的两条开发记录。八个会话独立编写代码，按目录和提示分工，未做操作系统级访问隔离。</p>
<h3>开发与测试分开</h3><p>每轮程序共用一批场景，按最差一项、总通过数、源码长度依次选择，保留起点参评。第一轮每项 24 次，第二轮每项 40 次。两轮都是开发结果。U 冻结后才另抽五项各 1,000 次，每项前 100 次再让原策略跑一遍作配对对照。两种字母任务共用初始布局。点击候选名能检查代码、开发实验与退步数。</p>
<h3>相机与仿真的限制</h3><p>测试中每项 200 次原始画面、800 次改变相机增益。将 RGB 像素乘以随机总增益 0.48 至 1.04 和各通道独立的 0.87 至 1.08，再取整并裁到 0–255。一次试验增益固定，控制器看不到该数值。没有移动光源、改变背景或使用真机。受扰场景只推一次。魔方只转一个面。五个任务保留原始机械臂时序。</p>
<p>回放每五个控制步取一帧头部视角，实际策略按需要读取头部或腕部图像。每侧结束后停留在终态。前两轮视频特意展示开发中暴露问题的样本，第三段取封存清单的第二个受扰样本。新场景实测使用本机 Python 重新运行 MuJoCo，不改变封存结果。</p>
<h3>复刻范围</h3><p>将 Weng 的两轮并行改码方法迁移到桌面仿真。编程由本次 Codex 会话完成，没有指定 Astra 6.3 Max，也未采用原实验的硬件或官方 JEPA 评测。策略运行时不使用语言模型、示范数据或神经网络。源码字节数不包括 NumPy、MuJoCo、机器人几何、评测器或页面。</p>
<p><a target="_blank" href="https://trinkle23897.github.io/beating-neural-nets/">方法和实验附录 ↗</a><a href="https://x.com/Trinkle23897/status/2137792253796175998" target="_blank">挑战原帖 ↗</a><a href="https://x.com/Trinkle23897/status/2137818220208046514" target="_blank">首条提示 ↗</a><a href="https://github.com/rippuzzle/11M-ACT/tree/8533bf30343477ed0408229fa8af19685395bbd8/sim" target="_blank">场景来源 ↗</a></p>`);
function choose(list,k,label){return Object.keys(list).map(id=>'<option value="'+id+'" '+(id===k?'selected':'')+'>'+esc(label(id))+'</option>').join('')}
$('fresh').onclick=()=>{
 if(!live)return modal('在本机重新运行仿真','<p>当前打开的是单文件记录。要运行新的 MuJoCo 场景，请在仓库目录依次执行 <code>python -m pip install -r requirements.txt</code>、<code>python fetch_scenes.py</code> 和 <code>python -B demo_server.py</code>，浏览器会自动打开本地页面。</p><p>选择任务和两个已冻结版本，评测器会为它们随机生成同一个场景。每次运行结束才显示画面。新试验不参与选优或封存测试。</p>');
 const options=Object.fromEntries(selectIds.map(k=>[k,true]));
 modal('在本机试一个新场景','<p>选择两个版本，实际运行两次 MuJoCo。两侧初始布局、相机增益与外力相同，完成后显示同步回放。</p><label>任务<select id="newtask">'+choose(tasks,'push',k=>tasks[k])+'</select></label><label>左侧<select id="v1">'+choose(options,'seed',name)+'</select></label><label>右侧<select id="v2">'+choose(options,'final',name)+'</select></label><button id="run">随机摆放并运行</button><p id="msg"></p>');
 $('run').onclick=async()=>{
  const l=$('v1').value,r=$('v2').value,t=$('newtask').value;
  if(l===r){$('msg').textContent='请选择两个不同版本。';return}
  const btn=$('run');btn.disabled=true;btn.textContent='正在计算两次物理仿真…';
  try{
   const res=await fetch('/compare',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({left:l,right:r,task:t})});
   if(!res.ok)throw Error(res.status);
   const c=await res.json();
   $('modal').close();showClip(c,true);
   $('story').textContent+=' 右边的得分仍为实验存档。点击上方轮次可回到原录像。'
  }catch(e){if($('msg'))$('msg').textContent='仿真没有完成，请检查本地服务窗口。'}
  finally{btn.disabled=false;btn.textContent='随机摆放并运行'}
 }
};
$('download').onclick=()=>save('final');
$('go').onclick=()=>setRun(!running);$('range').oninput=e=>{setRun(false);move(+e.target.value)};
$('pace').onclick=()=>{rate=({2:4,4:.5,.5:1,1:2})[rate];$('pace').textContent=rate+'×'};
$('end').onclick=()=>{setRun(false);move(duration)};
q('[data-stage]').forEach(b=>b.onclick=()=>show(+b.dataset.stage));
q('[data-k]').forEach(b=>b.onclick=()=>{mode=b.dataset.k;review()});
if(location.protocol==='http:'&&location.hostname==='127.0.0.1')fetch('/mode').then(r=>r.json()).then(x=>{live=x.engine==='MuJoCo';if(live)$('fresh').textContent='运行新场景 ↗'}).catch(()=>{});
show(0);requestAnimationFrame(frame);
