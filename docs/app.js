'use strict'
const $ = selector => document.querySelector(selector)
const { heroes, items, augments } = window.ARAM
const input = $('#query')
const mobile = matchMedia('(max-width: 980px)')
const getPref = key => { try { return localStorage.getItem('aram.'+key) } catch {} }
const setPref = (key,val) => { try { localStorage.setItem('aram.'+key,val) } catch {} }
let server = getPref('server') === 'cn' ? 'cn' : 'tw'
const byKey = key => heroes.find(h => h.key === key)
let current = byKey(location.hash.slice(1)) || byKey(getPref('hero')) || byKey('Ahri')
let live=false, picked=[], poolOpen=false, poolTier=0
let role = 'all', results = [], cursor = -1
const laneIcons = {
  all:['全部','<path d="M3 3h8v8H3zM13 3h8v8h-8zM3 13h8v8H3zM13 13h8v8h-8z"/>'],
  top:['上路','<path d="M2 2h20l-4 4H6v12l-4 4z"/><path opacity=".45" d="M22 6v16H6l4-4h8v-8zM9 9h6v6H9z"/>'],
  jungle:['打野','<path d="M2 6q6 4 8 9Q8 5 6 1q6 5 7 14L16 20l-4 3-6-6Q5 10 2 6m12 7 1-6 4-6-3 13-1 2zm3 4q1-6 6-10l-4 10-2 2z"/>'],
  mid:['中路','<path d="M2 18 18 2h4v4L6 22H2z"/><path opacity=".45" d="M2 14V2h12l-4 4H6v4zM10 22l4-4h4v-4l4-4v12z"/>'],
  bot:['下路','<path d="M22 2v20H2l4-4h12V6z"/><path opacity=".45" d="M2 18V2h16l-4 4H6v8zM9 9h6v6H9z"/>'],
  support:['辅助','<path d="m1 6 8 1 2 3-4 6-2-5H3zm22 0-8 1-2 3 4 6 2-5h2zM8 2h8l-4 6zm4 10 3 7-3 4-3-4z"/>']
}
const svg = content => '<svg viewBox="0 0 24 24" aria-hidden="true">'+content+'</svg>'
const bag = svg('<path d="M5 8h14l2 13H3zM9 10V6a3 3 0 0 1 6 0v4"/>')
const crystal = svg('<path d="m12 2 9 5v10l-9 5-9-5V7z"/><path d="m12 7 3 5-3 5-3-5z"/>')
const normalize = word => word.normalize('NFKD').toLowerCase().replace(/[^a-z0-9\u3400-\u9fff]/g,'')
const index = heroes.map(hero=>[hero,[...new Set([hero.tw,hero.name,hero.en,hero.cn,hero.key,...hero.aliases].map(normalize))]])
function score(words,q) {
  if(!q) return 0
  let best=Infinity
  for(const w of words) {
    if(w===q) return 0
    if(w.startsWith(q)) best=Math.min(best,1+w.length/100)
    else if(w.includes(q)) best=Math.min(best,2+w.length/100)
    else if(q.length>=3){
      let j=0
      for(const c of w) if(c===q[j]) j++
      if(j===q.length) best=Math.min(best,3+w.length/100)
      else if(q.length>=4 && Math.abs(w.length-q.length)<=1) {
        // A single typo, insertion, deletion or transposition in a name.
        let i=0
        while(i<w.length && w[i]===q[i]) i++
        if(w.slice(i+1)===q.slice(i+1)||w.slice(i)===q.slice(i+1)||w.slice(i+1)===q.slice(i)||
          (w[i]===q[i+1]&&w[i+1]===q[i]&&w.slice(i+2)===q.slice(i+2))) best=Math.min(best,4)
      }
    }
  }
  return best
}
function label(h){return server==='tw'?h.tw:h.name}
function drawGrid(reset=true){
  const query=normalize(input.value)
  $('#clear').hidden=!input.value
  $('kbd').hidden=!!input.value
  cursor=-1
  results=index.filter(([h])=>role==='all'||h.roles.includes(role))
    .map(([h,words])=>[h,score(words,query)]).filter(([,s])=>Number.isFinite(s)).sort((a,b)=>a[1]-b[1]).map(([h])=>h)
  for(const b of document.querySelectorAll('[data-role]')) b.setAttribute('aria-pressed',b.dataset.role===role)
  $('#grid').innerHTML=results.map((h,i)=>{
    const full=label(h)
    const short=full.length>4?full.split(/[·．和 ]/)[0].slice(0,4):full
    return `<button data-key="${h.key}" aria-label="${full} · ${h.name} · ${h.en}" title="${full} · ${h.cn} · ${h.en}" aria-pressed="${current===h}"><span class="portrait"><img src="assets/portraits/${h.key}.webp" alt="" loading="${i<35?'eager':'lazy'}"></span><span class="caption">${short}</span></button>`
  }).join('')
  $('#empty').hidden=!!results.length
  if(reset) $('#scroll').scrollTop=0
}
function switchCursor(step){
  if(!results.length)return
  cursor=Math.max(0,Math.min(results.length-1,cursor<0?0:cursor+step))
  $('#grid .highlight')?.classList.remove('highlight')
  const active=$('#grid').children[cursor]
  active.classList.add('highlight')
  active.scrollIntoView({block:'nearest'})
}
function icon(group,id){
  const gear=group==='items'?items[id]:augments[id]
  const name=gear[server]
  const other=gear[server==='tw'?'cn':'tw']
  return `<li class="tier${gear.tier||0}" title="${other}"><span class="art"><img loading="eager" src="assets/${group}/${id}.webp" alt=""></span><span class="gear-name">${name}</span></li>`
}
// Vertical focus of the centered splash artwork, relative to the cropped area.
const focus={Akali:19,Braum:11,Caitlyn:17,Darius:13,Diana:18,DrMundo:12,Fiora:12,Gangplank:5,Gwen:12,Hecarim:13,Illaoi:10,Jayce:17,Kennen:32,Khazix:27,KogMaw:38,LeeSin:14,Malphite:32,MissFortune:21,Naafiri:27,Nocturne:18,Rakan:14,Rammus:38,RekSai:31,Rell:16,Riven:29,Shaco:29,Swain:16,TahmKench:10,Taric:18,Teemo:19,Urgot:13,Viego:16,Viktor:11,Vladimir:12,Warwick:32,Yuumi:13,Zaahen:14}
function summary(build){
  return build.tip.replaceAll('心之钢',items[3084][server]).replace(/[@#]/g,mark=>'<strong>'+augments[build.augments[mark==='@'?0:1]][server]+'</strong>')
}
function drawGuide(){
  document.querySelectorAll('[data-server]').forEach(btn=>btn.setAttribute('aria-pressed',btn.dataset.server===server))
  document.title=label(current)+' · 海克斯大乱斗一图流'
  const h=current
  let other = server==='tw' ? '国服' : '台服'
  let second = server==='tw' ? h.name : h.tw
  $('#guide').innerHTML=`
    <div class="banner">
      <img class="splash" style="object-position:50% ${focus[h.key]??23}%" src="assets/splash/${h.key}.webp" alt="" fetchpriority="high">
      <div class="identity">
        <div class="english">${h.en}</div>
        <h2 class="${label(h).length>5?'long':''}">${label(h)}</h2>
        <div class="subtitle"><span>${other}</span>${second}<i></i>${h.cn}</div>
      </div>
    </div>
    <div class="modes" role="group" aria-label="查看模式">
      <button data-live="no" aria-pressed="${!live}">${svg('<path d="M3 4h6a3 3 0 0 1 3 3v13a4 4 0 0 0-3-2H3zM21 4h-6a3 3 0 0 0-3 3v13a4 4 0 0 1 3-2h6z"/>')}热门玩法</button>
      <button data-live="yes" aria-pressed="${live}">${crystal}实战选海克斯</button>
    </div>
    <div id="view"></div>`
  $('#guide').classList.toggle('live',live)
  if(live)return drawLive()
  $('#view').innerHTML=`<div class="cards">${h.builds.map((build,i)=>`
      <article>
        <h3><em>0${i+1}</em>${build.title}</h3>
        <p>${summary(build)}</p>
        <div class="choices">
          <section class="equipment">
            <h4>${bag}出装顺序</h4>
            <ol>${build.items.map(id=>icon('items',id)).join('')}</ol>
          </section>
          <section class="augments">
            <h4>${crystal}推荐海克斯</h4>
            <ul>${build.augments.slice(0,4).map(id=>augmentButton(id)).join('')}</ul>
          </section>
        </div>
      </article>`).join('')}</div>`
}
function browse(open) {
  const active=mobile.matches&&open
  document.body.classList.toggle('picking',active)
  $('#browse').setAttribute('aria-expanded',active)
  if(!active && mobile.matches) input.blur()
}
function select(h,writeHash=true){
  if(!h)return
  if(h!==current){picked=[];poolOpen=false;poolTier=0;live=false}
  current=h
  if(writeHash && location.hash!=='#'+h.key) location.hash=h.key
  setPref('hero',h.key)
  browse(false)
  input.blur()
  const hadQuery=!!input.value
  input.value=''
  if(!h.roles.includes(role)) role='all'
  drawGuide()
  drawGrid(false)
  if(mobile.matches) window.scrollTo(0,0)
  else if(hadQuery || !writeHash) $('#grid [aria-pressed="true"]')?.scrollIntoView({block:'nearest'})
}
$('#roles').innerHTML=Object.entries(laneIcons).map(([id,[title,path]])=>`<button data-role="${id}">${svg(path)}${title}</button>`).join('')
const tierNames=['全部','银色','金色','棱彩']
const poolIds=Object.keys(augments).map(Number)
const searchWords=new Map(poolIds.map(id=>{
  const a=augments[id]
  return [id,[a.tw,a.cn,a.en,...a.aliases].map(normalize)]
}))
const cross=svg('<path d="m6 6 12 12M6 18 18 6"/>')
function augmentButton(id,remove=false,translated=false){
  const a=augments[id], other=a[server==='tw'?'cn':'tw']
  const action=remove?'移除':'选入'
  return `<li class="tier${a.tier}"><button type="button" data-${remove?'remove':'pick'}="${id}" title="${action} · ${other}" aria-label="${action}${tierNames[a.tier]}海克斯 ${a[server]} ${other}">
    <span class="art"><img src="assets/augments/${id}.webp" alt="" loading="lazy"></span>
    <span class="gear-name">${a[server]}</span>${translated&&a[server]!==other?`<span class="other-name">${other}</span>`:''}${remove?cross:''}</button></li>`
}
function drawLive(){
  const {build,best}=recommend(window.ARAM,current,picked)
  const count=picked.length
  const finished=count===4
  $('#view').innerHTML=`<section class="draft">
    <div class="live-top">
      <h3>${finished?'已选海克斯':'选择第 '+(count+1)+' 个海克斯'}<small>${build.title}</small></h3>
      <button id="restart" ${count?'':'hidden'}>${svg('<path d="M3 4v6h6M3 10a9 9 0 1 1 2 8"/>')}重选</button>
    </div>
    <ul class="slots">${[0,1,2,3].map(i=>picked[i]?augmentButton(picked[i],true):`<li class="slot ${i===count?'next':''}">${i+1}</li>`).join('')}</ul>
    ${finished?`<div class="completed"><h4>${bag}出装顺序</h4><ol>${build.items.map(id=>icon('items',id)).join('')}</ol></div>`:`
    <div class="pool-search">
      <div class="field">${$('.field>svg').outerHTML}<input type="search" id="augQuery" aria-label="搜索海克斯名称或拼音首字母" placeholder="搜海克斯名称或首字母，如 SFKS" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search"><button id="erase" hidden aria-label="清空海克斯搜索">${cross}</button></div>
      <button id="togglePool" ${count?'':'hidden'}></button>
    </div>
    <div id="options"></div>`}</section>`
  if(finished)return
  const field=$('#augQuery')
  function refresh(){
    const q=normalize(field.value)
    const browsing=!count||poolOpen||!!q
    $('#togglePool').textContent=browsing?'看推荐':'海克斯池'
    $('#erase').hidden=!field.value
    const available=poolIds.filter(id=>!picked.includes(id))
    const priority=[...build.augments.slice(0,4),...current.rank,...poolIds]
    if(!browsing){
      $('#options').innerHTML=[3,2,1].map(tier=>`<section class="quality tier${tier}"><h4>${crystal}${tierNames[tier]}</h4><ul>${best[tier].map(id=>augmentButton(id)).join('')}</ul></section>`).join('')
      return
    }
    const matches=available.filter(id=>q||!poolTier||augments[id].tier===poolTier)
      .map(id=>({id,score:score(searchWords.get(id),q),rank:priority.indexOf(id)}))
      .filter(x=>Number.isFinite(x.score)).sort((a,b)=>a.score-b.score||a.rank-b.rank)
    $('#options').innerHTML=`${!q?`<div class="tiers">${[0,3,2,1].map(tier=>`<button data-tier="${tier}" class="tier${tier}" aria-pressed="${poolTier===tier}">${tierNames[tier]}</button>`).join('')}</div>`:''}
      ${matches.length?`<ul class="pool ${q?'matching':''}">${matches.map(m=>augmentButton(m.id,false,!!q)).join('')}</ul>`:`<p class="none">${picked.some(id=>searchWords.get(id).includes(q))?'已选过这个海克斯':'没有匹配的海克斯'}</p>`}`
  }
  field.oninput=refresh
  field.onkeydown=e=>{
    if(e.isComposing)return
    if(e.key==='Escape'){field.value='';poolOpen=false;field.blur();refresh()}
    if(e.key==='Enter'&&normalize(field.value)){
      e.preventDefault()
      $('#options .pool button')?.click()
    }
  }
  $('#erase').onclick=()=>{field.value='';refresh();field.focus()}
  $('#togglePool').onclick=()=>{poolOpen=!(poolOpen||field.value);poolTier=0;field.value='';refresh()}
  $('#options').onclick=e=>{
    const b=e.target.closest('[data-tier]')
    if(b){poolTier=Number(b.dataset.tier);refresh()}
  }
  refresh()
}
$('#guide').onclick=e=>{
  const b=e.target.closest('button')
  if(!b)return
  const {pick,remove,live:mode}=b.dataset
  if(mode){
    live=mode==='yes'
    drawGuide()
    if(live&&!mobile.matches) $('#augQuery')?.focus({preventScroll:true})
    return
  }
  if(pick){
    if(picked.length<4&&!picked.includes(+pick))picked.push(+pick)
  } else if(remove) picked=picked.filter(id=>id!==+remove)
  else if(b.id==='restart') picked=[]
  else return
  const wasLive=live
  live=true
  poolOpen=false
  poolTier=0
  if(wasLive)drawLive()
  else drawGuide()
  if(!mobile.matches)$('#augQuery')?.focus({preventScroll:true})
  if($('.modes').getBoundingClientRect().top<0) $('.modes').scrollIntoView({block:'start'})
}
$('#roles').onclick=e=>{
  const btn=e.target.closest('button')
  if(btn){role=btn.dataset.role===role?'all':btn.dataset.role;drawGrid()}
}
$('#grid').onclick=e=>select(byKey(e.target.closest('button')?.dataset.key))
$('#empty button').onclick=()=>{role='all'; input.value=''; drawGrid()}
$('.switch').onclick=e=>{
  if(!e.target.dataset.server) return
  server=e.target.dataset.server
  setPref('server',server)
  drawGrid(false)
  drawGuide()
}
input.onfocus=()=>browse(true)
input.oninput=()=>{browse(true);drawGrid()}
$('#clear').onclick=()=>{input.value='';input.focus();drawGrid()}
$('#browse').onclick=()=>{browse(true);drawGrid(false)}
function cancel(){input.value='';input.blur();browse(false);drawGrid()}
$('#cancel').onclick=cancel
mobile.onchange=cancel
window.addEventListener('hashchange',()=>{
  const h=byKey(location.hash.slice(1)) || byKey('Ahri')
  if(h!==current)select(h,false)
})
document.addEventListener('keydown',e=>{
  if(e.isComposing || e.altKey || e.metaKey || e.ctrlKey)return
  if(e.target.id==='augQuery')return
  if(e.key==='Escape')return cancel()
  if(e.key==='/' && live && $('#augQuery') && e.target!==input){
    e.preventDefault();$('#augQuery').focus();return
  }
  if(e.key==='/'&&e.target!==input){e.preventDefault();input.focus();input.select();return}
  if(e.target!==input)return
  if(e.key==='Enter')select(results[Math.max(cursor,0)])
  else if(e.key.startsWith('Arrow')&&(!['ArrowLeft','ArrowRight'].includes(e.key)||cursor>=0)){
    e.preventDefault()
    const cols=getComputedStyle($('#grid')).gridTemplateColumns.split(' ').length
    switchCursor({ArrowRight:1,ArrowLeft:-1,ArrowDown:cols,ArrowUp:-cols}[e.key])
  }
})
drawGrid()
drawGuide()
if(!mobile.matches) $('#grid [aria-pressed="true"]')?.scrollIntoView({block:'nearest'})
