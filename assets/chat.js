export default function({parentElement, data, setTriggerValue}) {
  const find = selector => parentElement.querySelector(selector)
  const root = find('#owl'), launcher = find('#launcher'), panel = find('#panel')
  const feed = find('#feed'), input = find('form input'), form = find('form')
  const ai=find('#ai'), local=data.provider==='ollama'
  const available=data.provider!=='off'
  const preference='zippto.useAI.'+data.provider
  find('#choice').hidden=!available
  find('#provider').textContent=data.label
  ai.checked=available
  try {ai.checked=available && sessionStorage.getItem(preference)!=='off'} catch {}
  function notice(){
    find('#notice').textContent=!available ? 'AI offline · dashboard calculations available' :
      !ai.checked ? 'Only dashboard calculations will be used.' :
      local ? 'AI runs on this server via Ollama.' :
      data.provider==='openrouter' ? 'Question and summaries go to OpenRouter and its model provider. Avoid private details.' :
      'Question and selected summaries go to Google. Avoid private details.'
  }
  ai.onchange=()=>{
    try {sessionStorage.setItem(preference, ai.checked?'on':'off')} catch {}
    notice()
  }
  notice()
  const storage = 'zippto.chat.position'
  const clamp = (n, max) => Math.max(12, Math.min(n, max))
  let position = null
  try { position = JSON.parse(sessionStorage.getItem(storage)) } catch {}
  function layout() {
    const w = window.innerWidth, h = window.visualViewport?.height || innerHeight
    const x = clamp(position?.x ?? w-74, w-64), y = Math.max(62,clamp(position?.y ?? h-74,h-64))
    Object.assign(root.style,{left:x+'px',top:y+'px',bottom:'auto',right:'auto'})
    const height = Math.max(175, Math.min(panel.classList.contains('large') ? 750 : 570,h-86))
    const above = y-height-10 >= 62
    const top = above ? y-height-10 : Math.max(62, Math.min(h-height-12,y+62))
    Object.assign(panel.style,{height:height+'px', top:top+'px',
      left:clamp(x+52-panel.offsetWidth,w-panel.offsetWidth-12)+'px'})
  }
  function toggle(open) {
    panel.hidden = !open
    launcher.setAttribute('aria-expanded',String(open))
    layout()
    if(open) {feed.scrollTop=feed.scrollHeight; input.focus({preventScroll:true})}
    else launcher.focus({preventScroll:true})
  }
  let start, moved=false
  launcher.onpointerdown = e => {
    moved=false
    start={x:e.clientX,y:e.clientY,left:root.offsetLeft,top:root.offsetTop}
    launcher.setPointerCapture(e.pointerId)
  }
  launcher.onpointermove = e => {
    if(!start) return
    const dx=e.clientX-start.x, dy=e.clientY-start.y
    if(!moved && Math.hypot(dx,dy)<5) return
    moved=true
    position={x:start.left+dx,y:start.top+dy}
    layout()
  }
  launcher.onpointerup = launcher.onpointercancel = () => {
    start=null
    if(moved) try {sessionStorage.setItem(storage,JSON.stringify(position))} catch {}
  }
  launcher.onclick = e => {if(!moved || !e.detail) toggle(panel.hidden); moved=false}
  find('#expand').onclick=()=>{panel.classList.toggle('large'); layout()}
  find('#close').onclick=()=>toggle(false)
  root.onkeydown=e=>{if(e.key==='Escape') toggle(false)}
  function add(tag, text, css='', parent=feed) {
    const node=document.createElement(tag)
    node.textContent=text
    node.className=css
    parent.append(node)
    return node
  }
  function submit(prompt) {
    if(!prompt || form.dataset.busy) return
    form.dataset.busy='true'
    for(const button of root.querySelectorAll('#shortcuts button, .sample, .link, form button')) button.disabled=true
    input.value=''
    add('div',prompt,'question')
    add('small', ai.checked ? 'Checking the data and preparing an explanation…' : 'Checking deliveries…')
    feed.scrollTop=feed.scrollHeight
    input.focus({preventScroll:true})
    setTriggerValue('action',{id:Date.now(),prompt,ai:ai.checked})
  }
  form.onsubmit=e=>{e.preventDefault();submit(input.value.trim())}
  find('#clear').onclick=()=>setTriggerValue('action',{id:Date.now(),clear:true})
  delete form.dataset.busy
  for(const button of root.querySelectorAll('#shortcuts button, form button')) button.disabled=false
  feed.replaceChildren()
  function details(parent, label, open=false){
    const box=add('details','','',parent)
    box.open=open
    add('summary',label,'',box)
    return box
  }
  function download(rows, parent){
    const button=add('button','Download CSV','link',parent)
    button.onclick=()=>{
      const encode=value=>'"'+String(value).replaceAll('"','""')+'"'
      const csv=rows.map(row=>row.map(encode).join(',')).join('\r\n')
      const link=document.createElement('a')
      link.href=URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'}))
      link.download='zippto_answer.csv'
      link.click()
      setTimeout(()=>URL.revokeObjectURL(link.href),1500)
    }
  }
  for(const button of find('#shortcuts').querySelectorAll('button')){
    button.onclick=()=>submit(button.textContent)
  }
  add('small','Zippto · IST · Include filters in your question. Sidebar selections are separate.')
  if(!data.history?.length){
    add('div','What would you like to check?','title')
    add('p','Compare cities, explore costs or inspect the SQL. Follow up with “What about week 3?” after a calculation.','intro')
    for(const q of ['Night margin per order by city','Night orders','Did free delivery work?','What if volume grows 20%?','Forecast next 4 weeks']){
      add('button',q,'sample').onclick=()=>submit(q)
    }
  }
  let latest
  for(const item of data.history||[]){
    latest=add('div',item.prompt,'question')
    const card=add('div','','result')
    if(item.error) add('span',item.error,'',card)
    else {
      add('small',item.metric,'',card)
      add('div',item.value,'value',card)
      add('small',item.scope,'',card)
      if(item.note) add('p',item.note,'',card)
    }
    if(item.interpreted) add('small','Interpreted as · '+item.interpreted,'source',card)
    if(item.ai){
      const box=add('div','','ai-note',card)
      add('strong','AI interpretation', '',box)
      add('p',item.ai,'',box)
    }
    if(item.mode) add('small',item.mode,'mode',card)
    const rows=item.rows||[]
    const target=rows.length>8 ? add('div','','sheet',card) : card
    for(const [city,value,width,negative] of rows){
      const line=add('div',city,'line',target)
      add('b',value,'',line)
      const bar=add('div','','bar',target)
      bar.style.width=width+'%'
      if(negative) bar.style.background='#fb947f'
    }
    if(rows.length) download([['Selection',item.metric],...rows.map(r=>r.slice(0,2))],card)
    if(item.table){
      const box=details(card,'Evidence · '+(item.table.length-1)+' rows',item.table.length<=6)
      const sheet=add('div','','sheet',box)
      const table=add('table','','',sheet)
      for(const [i,values] of item.table.entries()){
        const tr=add('tr','','',table)
        for(const value of values) add(i?'td':'th',value,'',tr)
      }
      download(item.table,box)
    }
    if(item.sql) add('pre',item.sql,'',details(card,'View SQL'))
    if(item.source) add('small',item.source,'source',card)
    if(item.actions){
      const options=add('div','','options',card)
      if(item.actions.length>20){
        const search=add('input','','search',card)
        card.insertBefore(search,options)
        search.placeholder='Find a table…'
        search.setAttribute('aria-label','Find a table')
        search.oninput=()=>{
          for(const btn of options.children)btn.hidden=!btn.textContent.toLowerCase().includes(search.value.toLowerCase())
        }
      }
      for(const label of item.actions) add('button',label,'link',options).onclick=()=>submit(label)
    }
  }
  layout()
  if(latest) feed.scrollTop=latest.offsetTop-feed.offsetTop-10
  window.addEventListener('resize',layout)
  window.visualViewport?.addEventListener('resize',layout)
  return ()=>{window.removeEventListener('resize',layout);window.visualViewport?.removeEventListener('resize',layout)}
}
