const chat = document.querySelector('#chat'), leads = document.querySelector('#leads');
const input = document.querySelector('#message');
let session = crypto.randomUUID(), busy = false;
function el(tag, text, cls) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
async function request(path, data) {
  const r = await fetch(path, data === undefined ? {} : {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)
  });
  const body = await r.json();
  if (!r.ok) throw Error(body.detail || 'Ошибка запроса');
  return body;
}
async function refresh() {
  try {
    const rows = await request('/api/leads');
    leads.replaceChildren();
    if (!rows.length) leads.append(el('p','Заявок пока нет.'));
    for (const row of rows) leads.append(el('article',
      '№ '+row.id+' · '+row.status+'\n'+row.company_name+' · '+row.contact_name+
      '\n'+row.phone+'\n'+row.items_summary+'\n'+row.total_kzt.toLocaleString('ru-RU')+
      ' ₸'+(row.vat_included?' с НДС':' без НДС')+'\n'+row.created_at, 'lead'));
  } catch(e) { leads.replaceChildren(el('p', e.message)); }
}
function toggle(value) {
  busy=value;
  document.querySelectorAll('button').forEach(b=>b.disabled=value);
}
async function send(message) {
  if (busy || !message.trim()) return;
  toggle(true);
  chat.append(el('div','Вы\n'+message,'msg user'));
  input.value='';
  try {
    const result = await request('/api/chat',{session_id:session,message});
    chat.append(el('div','Агент\n'+result.text,'msg'));
    if (result.tool_calls.length) {
      const details = el('details','');
      details.open=true;
      details.append(el('summary','Вызванные инструменты (Tool Calls)'));
      for (const call of result.tool_calls) {
        const card=el('div',call.name,'tool');
        card.append(el('pre',JSON.stringify({arguments:call.arguments,result:call.result},null,2)));
        details.append(card);
      }
      chat.append(details);
    }
  } catch(e) { chat.append(el('div',e.message,'msg')); }
  finally { await refresh(); toggle(false); }
}
document.querySelector('#form').addEventListener('submit',e=>{e.preventDefault();send(input.value);});
document.querySelectorAll('[data-prompt]').forEach(b=>b.onclick=()=>send(b.dataset.prompt));
document.querySelector('#reset').onclick=async()=>{
  if(busy)return;
  toggle(true);
  try { await request('/api/reset',{session_id:session}); session=crypto.randomUUID(); chat.replaceChildren(); }
  catch(e){chat.append(el('div',e.message,'msg'));}
  finally{toggle(false);}
};
refresh();
