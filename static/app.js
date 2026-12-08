const API = ''

const $ = selector => document.querySelector(selector)
const main = $('#main'), modal = $('#modal'), user = $('#user')
const esc = value => String(value ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const statuses = {draft:'Черновик',published:'Опубликовано',archived:'В архиве'}
let users=[], spaces=[], version=0
const author = id => users.find(u=>u.id===id)?.username || 'Автор №'+id
const spaceName = id => spaces.find(s=>s.id===Number(id))?.name || 'Пространство №'+id


async function request(path,method='GET',body){

  const response=await fetch(API+path,{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
  const data=await response.json().catch(()=>null)
  if(!response.ok){
    const detail=data?.detail
    throw Object.assign(Error(Array.isArray(detail)?detail.map(e=>e.msg).join(', '):detail||'Ошибка API '+response.status),{status:response.status})
  }
  return data
}
function report(error){
  const el=modal.open?$('#create p'):$('#error')
  el.hidden=false
  el.textContent=error.message
  el.scrollIntoView({block:'nearest'})
}
function submit(selector,action){
  $(selector).onsubmit=async e=>{
    e.preventDefault()
    const form=e.currentTarget, button=form.querySelector('button')
    const values=Object.fromEntries(new FormData(form))
    for(const key of ['title','name','comment']){
      if(key in values && !values[key].trim()) return report(Error('Заполните поле без пустых строк'))
    }
    button.disabled=true
    $('#error').hidden=true
    try{await action(values)}catch(error){report(error)}
    finally{button.disabled=false}
  }
}
function cover(i){
  const [base,dark,light]=[['#dcebe1','#286957','#92c4a4'],['#e1e6fa','#435ca1','#a2b3ee'],['#fbe6d6','#be5835','#f4ac77']][i%3]
  const art=[
    '<circle cx="293" cy="33" r="22" fill="#faf6d7"/><path d="M0 130Q125 -70 260 130Z"/><path fill="'+dark+'" d="M70 130Q210 -5 380 78V130Z"/>',
    '<g transform="translate(180 65) rotate(-32)">'+[0,1,2,3,4,5].map(n=>'<rect x="'+(n*46-130)+'" y="-95" rx="20" width="38" height="190" fill="'+(n%2?dark:light)+'"/>').join('')+'</g>',
    '<circle cx="122" cy="79" r="75"/><circle cx="230" cy="48" r="68" fill="'+dark+'"/><path d="M110 120Q185 -15 270 120" fill="#ffce96"/>'
  ]
  return '<svg aria-hidden="true" viewBox="0 0 360 118" preserveAspectRatio="xMidYMid slice" fill="'+light+'"><rect width="360" height="118" fill="'+base+'"/>'+art[i%3]+'</svg>'
}
function home(){
  main.innerHTML='<div class="bar"><h1>Пространства</h1><button id="new">＋ Создать пространство</button></div><input type="search" id="search" placeholder="Поиск по названию" aria-label="Поиск по названию"><div class="cards"></div>'
  $('#new').onclick=()=>{$('#create p').textContent='';modal.showModal()}
  const filter=()=>{
    $('.cards').innerHTML=spaces.map((s,i)=>s.name.toLowerCase().includes($('#search').value.toLowerCase().trim())?
      `<a class="card" href="#/space/${s.id}">${cover(i)}<section><h3>${esc(s.name)}</h3><p>${esc(s.description)}</p><footer>Открыть <span>→</span></footer></section></a>`:'').join('') || (spaces.length?'Ничего не найдено':'Создайте первое пространство')
  }
  $('#search').oninput=filter
  filter()
}
submit('#create',async ({name,description})=>{
  const s=await request('/spaces','POST',{name:name.trim(),description,owner_id:Number(user.value)})
  modal.close()
  $('#create').reset()
  location.hash='/space/'+s.id
})
function tree(pages,base,current){
  const seen=new Set()
  function visit(p,depth){
    if(seen.has(p.id)) return ''
    seen.add(p.id)
    return `<a class="${current===p.id?'active':''}" style="padding-left:${8+Math.min(6,depth)*15}px" href="${base}/${p.id}">${depth?'↳ ':''}${esc(p.title)}</a>`+
      pages.filter(child=>child.parent_id===p.id).map(child=>visit(child,depth+1)).join('')
  }
  return [...pages.filter(p=>!p.parent_id),...pages].map(p=>visit(p,0)).join('')
}
function markdown(text){
  if(!window.marked || !window.DOMPurify) return '<pre>'+esc(text)+'</pre>'
  return DOMPurify.sanitize(marked.parse(text||''),{USE_PROFILES:{html:true},FORBID_TAGS:['style','form','input','button','select','textarea'],FORBID_ATTR:['style','id','name']})
}
async function workspace(sid,target,v){
  const base='#/space/'+sid, id=Number(target)
  const [pages,p,comments]=await Promise.all([request('/spaces/'+sid+'/pages'),
    id?request('/pages/'+id):null,id?request('/comments?page_id='+id).catch(e=>{if(e.status===404)return null;throw e}):[]])
  if(v!==version)return
  if(p && p.space_id!==sid)throw Error('Страница относится к другому пространству')
  main.innerHTML=`<div class="bar"><h1>${esc(spaceName(sid))}</h1><a class="btn" href="${base}/new">＋ Новая страница</a></div>
    <div class="layout"><aside class="panel"><h2>Страницы</h2>${tree(pages,base,id)||'Список пока пуст'}</aside><div id="detail"></div></div>`
  const detail=$('#detail')
  function edit(){
    detail.innerHTML=`<form class="panel" id="edit"><h2>${p?'Редактирование':'Новая страница'}</h2>
      <label>Заголовок<input name="title" required maxlength="200" value="${esc(p?.title)}"></label>
      ${p?'':'<label>Родительская страница<select name="parent"><option value="">Без родителя</option>'+pages.map(x=>'<option value="'+x.id+'">'+esc(x.title)+'</option>').join('')+'</select></label>'}
      <label>Текст в Markdown<textarea name="content" rows="10">${esc(p?.content)}</textarea></label>
      <div class="flex"><button>Сохранить</button><button type="button" class="light" id="cancel">Отмена</button></div></form>`
    $('#cancel').onclick=()=>p?view():location.hash=base
    submit('#edit',async ({title,content,parent})=>{
      const body={title:title.trim(),content}
      if(p){
        await request('/pages/'+id,'PUT',body)
        Object.assign(p,body)
        Object.assign(pages.find(x=>x.id===id)||{},body)
        $('aside').innerHTML='<h2>Страницы</h2>'+tree(pages,base,id)
        view()
      }else{
        const saved=await request('/pages','POST',{...body,space_id:sid,parent_id:Number(parent)||null,author_id:Number(user.value)})
        location.hash=base+'/'+saved.id
      }
    })
  }
  function view(){
    detail.innerHTML=`<section class="panel"><div class="bar"><span class="badge ${esc(p.status)}">${esc(statuses[p.status])}</span>${comments?'<button class="light" id="change">Редактировать</button>':''}</div>
      <h2>${esc(p.title)}</h2><span class="muted">${esc(author(p.author_id))}</span>
      <article>${markdown(p.content)}</article>
      <form class="flex" id="status"><select name="status" aria-label="Статус">${Object.entries(statuses).map(([k,label])=>`<option value="${k}" ${k===p.status?'selected':''}>${label}</option>`).join('')}</select><button>Сменить статус</button></form></section>
      ${comments?`<section class="panel"><h2>Комментарии · ${comments.length}</h2>${comments.map(c=>`<div class="comment"><b>${esc(author(c.author_id))}</b><p>${esc(c.content)}</p></div>`).join('')}
      <form id="comment"><label>Новый комментарий<textarea name="comment" rows="2" required></textarea></label><button>Отправить</button></form></section>`:'<p>Для комментариев и редактирования подключите расширение из compose.g.yaml.</p>'}`
    if(comments) $('#change').onclick=edit
    submit('#status',async ({status})=>{
      if(status!==p.status)await request('/pages/'+id+'/status','PATCH',{status})
      p.status=status
      view()
    })
    if(comments) submit('#comment',async ({comment})=>{
      comments.push(await request('/comments','POST',{page_id:id,author_id:Number(user.value),content:comment.trim()}))
      view()
    })
  }
  if(p)view()
  else if(target==='new')edit()
  else detail.innerHTML='<div class="panel">'+(pages.length?'Выберите страницу из списка':'Добавьте первую страницу в это пространство')+'</div>'
}
function table(title,headers,rows){
  return `<section class="panel"><h2>${title}</h2>${rows.length?'<table><thead><tr>'+headers.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+esc(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table>':'Пока нет данных'}</section>`
}
async function analytics(v){
  const data=await request('/analytics/summary').catch(e=>{
    if(e.status===404)throw Error('Аналитика пока не подключена. См. README-G.md.')
    throw e
  })
  if(v!==version)return
  main.innerHTML='<div class="bar"><h1>Аналитика</h1><button id="refresh">Обновить</button></div>'+
    (data.notice?'<p class="muted">'+esc(data.notice)+'</p>':'')+
    table('Создание страниц',['Дата','Создано'],data.pages_by_day.map(x=>[x.day,x.count]))+
    table('Популярные страницы',['Страница','Просмотры'],data.top_pages.map(x=>[x.title||'№'+(x.page_id??x.id),x.views]))+
    table('Активность пространств',['Дата','Пространство','Страницы','Из них опубликовано','Комментарии'],data.space_daily_stats.map(x=>[x.day,spaceName(x.space_id),x.pages_count,x.published_count,x.comments_count]))
  $('#refresh').onclick=route
}
async function route(){
  const v=++version
  const [,screen,sid,target]=location.hash.split('/')
  $('#error').hidden=true
  modal.close()
  main.textContent='Загрузка…'
  $('#stats').classList.toggle('active',screen==='stats')
  $('#spaces').classList.toggle('active',screen!=='stats')
  try{
    const result=await Promise.all([request('/users'),request('/spaces')])
    if(v!==version)return
    ;[users,spaces]=result
    const old=user.value
    user.innerHTML=users.map(u=>`<option value="${u.id}">${esc(author(u.id))}</option>`).join('')
    if(users.some(u=>String(u.id)===old))user.value=old
    if(!users.length)throw Error('Нет авторов. Проверьте начальные данные в users.')
    if(screen==='stats')await analytics(v)
    else if(screen==='space' && Number(sid))await workspace(Number(sid),target,v)
    else home()
  }catch(error){
    if(v!==version)return
    main.innerHTML='<button id="retry">Повторить</button>'
    $('#retry').onclick=route
    report(error)
  }
}
window.addEventListener('hashchange',route)
window.addEventListener('load',()=>{
  const article=$('article')
  if(article?.firstElementChild?.matches('pre:only-child') && !article.querySelector('code'))article.innerHTML=markdown(article.textContent)
})
route()
