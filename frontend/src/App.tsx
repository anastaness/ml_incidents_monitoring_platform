import { useEffect, useMemo, useState } from 'react'
import {
  Activity, AlertTriangle, ArrowDownRight, ArrowUpRight, Bell, BookOpen, Check,
  ChevronDown, ChevronRight, CircleHelp, Clock3, Database, Eye, FileText, Gauge,
  KeyRound, LayoutDashboard, LockKeyhole, LogOut, Menu, Plus, Search, Settings2,
  Shield, ShieldCheck, Sparkles, Trash2, Users, X, Zap
} from 'lucide-react'
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis
} from 'recharts'
import { api, errorMessage, type User, type Incident, type Model, type Permission, type AccessRequest, type Audit } from './api'

type Page = 'overview'|'incidents'|'models'|'access'|'audit'
const demoTrend = [{d:'09:00',v:96.8},{d:'10:00',v:97.1},{d:'11:00',v:96.4},{d:'12:00',v:97.6},{d:'13:00',v:97.2},{d:'14:00',v:98.1},{d:'15:00',v:97.8},{d:'16:00',v:98.4}]
const colors = ['#fa493f','#7d73ed','#3bc7a3','#e5b64f','#4da6d9']
const typeNames:Record<string,string> = {data_drift:'Data drift',concept_drift:'Concept drift',performance_degradation:'Performance degradation',data_quality:'Data quality',inference_failure:'Inference failure'}
const statusNames:Record<string,string> = {open:'Открыт',investigating:'В работе',resolved:'Решён',pending:'Ожидает'}
const fmt = (s?:string) => s ? new Date(s).toLocaleString('ru-RU',{day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit'}) : '—'

function App() {
  const [user,setUser] = useState<User|null>(null)
  const [page,setPage] = useState<Page>('overview')
  const [collapsed,setCollapsed] = useState(false)
  const [notice,setNotice] = useState('')
  const [refresh,setRefresh] = useState(0)
  useEffect(()=>{ const token=localStorage.getItem('ml_token'); if(token) api.get('/api/me').then(r=>setUser(r.data)).catch(()=>{localStorage.removeItem('ml_token')}) },[])
  const notify=(s:string)=>{setNotice(s); window.setTimeout(()=>setNotice(''),4200)}
  const logout=()=>{localStorage.removeItem('ml_token');setUser(null);setPage('overview')}
  if(!user) return <Auth onLogin={u=>setUser(u)} />
  return <div className="app-shell">
    <aside className={`sidebar ${collapsed?'collapsed':''}`}>
      <div className="brand"><div className="brand-mark"><Activity size={19}/></div><span>ML<span className="brand-red">/</span>MONITOR</span></div>
      <div className="workspace-label">WORKSPACE <span className="live-dot"/></div>
      <nav>
        <NavItem icon={<LayoutDashboard/>} label="Обзор" active={page==='overview'} onClick={()=>setPage('overview')} />
        <NavItem icon={<AlertTriangle/>} label="Инциденты" active={page==='incidents'} onClick={()=>setPage('incidents')} />
        <NavItem icon={<Database/>} label="ML-модели" active={page==='models'} onClick={()=>setPage('models')} />
        <div className="nav-separator"/>
        <div className="workspace-label">SECURITY</div>
        <NavItem icon={<ShieldCheck/>} label="Доступы" active={page==='access'} onClick={()=>setPage('access')} />
        <NavItem icon={<FileText/>} label="Журнал аудита" active={page==='audit'} onClick={()=>setPage('audit')} />
      </nav>
      <div className="sidebar-bottom">
        <div className="security-card"><div className="security-icon"><LockKeyhole size={15}/></div><div><b>DAC enabled</b><small>Доступ контролируется владельцем</small></div></div>
        <div className="user-mini"><div className="avatar">{user.login.slice(0,1).toUpperCase()}</div><div className="user-mini-info"><b>{user.login}</b><small>Пользователь</small></div><button className="icon-button" title="Выйти" onClick={logout}><LogOut size={16}/></button></div>
      </div>
    </aside>
    <main className="main-area">
      <header className="topbar">
        <button className="icon-button mobile-menu" onClick={()=>setCollapsed(!collapsed)}><Menu size={18}/></button>
        <div className="crumb">Workspace <ChevronRight size={13}/> <b>{({overview:'Обзор',incidents:'Инциденты',models:'Каталог моделей',access:'Управление доступом',audit:'Журнал аудита'} as any)[page]}</b></div>
        <div className="topbar-actions"><span className="api-state"><span className="live-dot"/> API session active</span><button className="icon-button" title="Уведомления"><Bell size={17}/></button><div className="top-avatar">{user.login.slice(0,1).toUpperCase()}</div></div>
      </header>
      <div className="page-wrap">
        {page==='overview'&&<Overview user={user} go={setPage} key={refresh}/>}
        {page==='incidents'&&<Incidents user={user} notify={notify} refresh={()=>setRefresh(x=>x+1)}/>}
        {page==='models'&&<Models/>}
        {page==='access'&&<Access user={user} notify={notify}/>}
        {page==='audit'&&<AuditPage notify={notify}/>}
      </div>
    </main>
    {notice&&<div className="toast"><Check size={16}/>{notice}<button onClick={()=>setNotice('')}><X size={14}/></button></div>}
  </div>
}

function NavItem({icon,label,active,onClick}:{icon:any;label:string;active:boolean;onClick:()=>void}) {
 return <button className={`nav-item ${active?'active':''}`} onClick={onClick}><span className="nav-icon">{icon}</span><span>{label}</span>{active&&<i/>}</button>
}

function Auth({onLogin}:{onLogin:(u:User)=>void}) {
 const [tab,setTab]=useState<'login'|'register'>('login'),[login,setLogin]=useState(''),[password,setPassword]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('')
 const checks=[['Не менее 8 символов',password.length>=8],['Заглавная буква',/[A-Z]/.test(password)],['Строчная буква',/[a-z]/.test(password)],['Цифра',/\d/.test(password)],['Спецсимвол',/[^A-Za-z0-9]/.test(password)]]
 async function submit(e:React.FormEvent){e.preventDefault();setError('');setBusy(true);try{
   if(tab==='register'){await api.post('/api/register',{login,password})}
   const r=await api.post('/api/login',{login,password});localStorage.setItem('ml_token',r.data.access_token)
   const me=await api.get('/api/me');onLogin(me.data)
 }catch(err){setError(errorMessage(err))}finally{setBusy(false)}}
 return <div className="auth-screen"><div className="auth-glow glow-red"/><div className="auth-glow glow-purple"/>
  <div className="auth-left"><div className="brand auth-brand"><div className="brand-mark"><Activity size={19}/></div><span>ML<span className="brand-red">/</span>MONITOR</span></div>
   <div className="auth-hero"><div className="eyebrow"><span className="live-dot"/> INCIDENT INTELLIGENCE PLATFORM</div><h1>Keep your models<br/><em>under control.</em></h1><p>Единое пространство для мониторинга ML-моделей, расследования инцидентов и управления доступом.</p>
    <div className="auth-feature"><ShieldCheck size={17}/><span>Discretionary access control</span><span className="feature-line"/></div><div className="auth-feature"><Activity size={17}/><span>Model health observability</span><span className="feature-line"/></div>
   </div><div className="auth-foot">SECURE WORKSPACE <span>·</span> BUILD 0.1.0</div>
  </div>
  <div className="auth-right"><form className="auth-card" onSubmit={submit}>
   <div className="auth-card-top"><div className="tiny-label">WELCOME BACK</div><div className="auth-symbol"><KeyRound size={19}/></div></div>
   <h2>{tab==='login'?'Вход в систему':'Создать аккаунт'}</h2><p className="muted">{tab==='login'?'Введите учётные данные для продолжения':'Зарегистрируйтесь, чтобы получить доступ к платформе'}</p>
   <div className="auth-tabs"><button type="button" className={tab==='login'?'selected':''} onClick={()=>{setTab('login');setError('')}}>Вход</button><button type="button" className={tab==='register'?'selected':''} onClick={()=>{setTab('register');setError('')}}>Регистрация</button></div>
   <label className="field-label">ЛОГИН</label><input className="field" value={login} onChange={e=>setLogin(e.target.value)} placeholder="your.login" minLength={3} maxLength={32} required autoComplete="username"/>
   <label className="field-label">ПАРОЛЬ</label><input className="field" type="password" value={password} onChange={e=>setPassword(e.target.value)} placeholder="••••••••••" required autoComplete={tab==='login'?'current-password':'new-password'}/>
   {tab==='register'&&<div className="password-checks">{checks.map(([label,ok])=><div className={ok?'pass':'fail'} key={label as string}><span>{ok?'✓':'○'}</span>{label as string}</div>)}</div>}
   {error&&<div className="error-box"><AlertTriangle size={15}/>{error}</div>}
   <button className="primary-button auth-submit" disabled={busy}>{busy?'Подождите…':tab==='login'?'Войти в систему':'Создать аккаунт'}<ChevronRight size={17}/></button>
   <div className="auth-note"><LockKeyhole size={13}/> Защищённое соединение · Пароли хранятся в виде хэша</div>
  </form></div>
 </div>
}

function PageHeading({kicker,title,description,action}:{kicker:string;title:string;description:string;action?:any}) {
 return <div className="page-heading"><div><div className="eyebrow">{kicker}</div><h1>{title}</h1><p>{description}</p></div>{action}</div>
}
function Metric({label,value,delta,color,icon}:{label:string;value:string;delta:string;color:string;icon:any}) {
 return <div className="metric-card"><div className="metric-top"><span>{label}</span><span className={`metric-icon ${color}`}>{icon}</span></div><div className="metric-value">{value}</div><div className="metric-bottom"><span className="delta">{delta}</span><span>vs. previous period</span></div></div>
}
function Overview({user,go}:{user:User;go:(p:Page)=>void}) {
 const [incidents,setIncidents]=useState<Incident[]>([]),[models,setModels]=useState<Model[]>([]),[loading,setLoading]=useState(true),[error,setError]=useState('')
 useEffect(()=>{Promise.all([api.get('/api/incidents'),api.get('/api/models')]).then(([a,b])=>{setIncidents(a.data);setModels(b.data)}).catch(e=>setError(errorMessage(e))).finally(()=>setLoading(false))},[])
 const open=incidents.filter(i=>i.status!=='resolved').length
 const chartData=[{name:'Mon',critical:3,warning:5},{name:'Tue',critical:5,warning:7},{name:'Wed',critical:2,warning:4},{name:'Thu',critical:6,warning:5},{name:'Fri',critical:4,warning:8},{name:'Sat',critical:2,warning:3},{name:'Sun',critical:3,warning:4}]
 return <><PageHeading kicker="SYSTEM OVERVIEW / 01" title={`Добрый день, ${user.login}`} description="Сводная картина состояния моделей и активности инцидентов." action={<button className="outline-button" onClick={()=>go('incidents')}><Plus size={16}/> Новый инцидент</button>}/>
 {error&&<div className="error-box"><AlertTriangle size={15}/>{error}</div>}
 <div className="metric-grid"><Metric label="Активные инциденты" value={loading?'—':String(open)} delta="Live from API" color="red" icon={<AlertTriangle size={17}/>}/><Metric label="Модели в каталоге" value={loading?'—':String(models.length)} delta="Catalog records" color="purple" icon={<Database size={17}/>}/><Metric label="Доступные ресурсы" value={loading?'—':String(incidents.length)} delta="С учётом DAC" color="green" icon={<Shield size={17}/>}/><Metric label="Platform uptime" value="99.94%" delta="Demo visualization" color="yellow" icon={<Zap size={17}/>}/></div>
 <div className="dashboard-grid">
  <section className="panel chart-panel"><div className="panel-head"><div><h3>Incident activity</h3><p>Количество событий по дням · демонстрационная визуализация</p></div><span className="panel-chip">LAST 7 DAYS</span></div><div className="chart-area"><ResponsiveContainer width="100%" height="100%"><BarChart data={chartData} barGap={5}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#292d34"/><XAxis dataKey="name" axisLine={false} tickLine={false} tick={{fill:'#777f8d',fontSize:11}}/><YAxis axisLine={false} tickLine={false} tick={{fill:'#777f8d',fontSize:11}}/><Tooltip contentStyle={{background:'#191d22',border:'1px solid #343943',borderRadius:8,color:'#f4f4f5'}}/><Bar dataKey="critical" name="Critical" fill="#fa493f" radius={[4,4,0,0]}/><Bar dataKey="warning" name="Warning" fill="#7d73ed" radius={[4,4,0,0]}/></BarChart></ResponsiveContainer></div><div className="legend"><span><i className="dot red-bg"/>Critical</span><span><i className="dot purple-bg"/>Warning</span></div></section>
  <section className="panel health-panel"><div className="panel-head"><div><h3>Platform health</h3><p>Справочные показатели · demo</p></div><span className="status-pill ok">● NOMINAL</span></div><div className="health-score"><div className="score-ring"><strong>98.4<small>%</small></strong><span>HEALTH SCORE</span></div></div><div className="health-list"><div><span>API response time</span><b>124 ms</b></div><div><span>Inference success</span><b className="green-text">99.2%</b></div><div><span>Data pipeline</span><b className="green-text">Operational</b></div></div></section>
  <section className="panel wide-panel"><div className="panel-head"><div><h3>Recent incidents</h3><p>Инциденты, к которым у вас есть доступ</p></div><button className="text-button" onClick={()=>go('incidents')}>Все инциденты <ChevronRight size={14}/></button></div>
   {loading?<div className="empty-state">Загрузка данных…</div>:incidents.length===0?<div className="empty-state">Пока нет доступных инцидентов. Создайте первый.</div>:<div className="table-wrap"><table><thead><tr><th>ИНЦИДЕНТ</th><th>ТИП</th><th>СТАТУС</th><th>СОЗДАН</th></tr></thead><tbody>{incidents.slice(0,5).map(i=><tr key={i.id}><td><b className="incident-name">#{i.id} {i.title}</b><small>Owner ID: {i.owner_id}</small></td><td>{typeNames[i.incident_type]||i.incident_type}</td><td><span className={`status-pill ${i.status==='resolved'?'ok':'warning'}`}>{statusNames[i.status]||i.status}</span></td><td className="mono">{fmt(i.created_at)}</td></tr>)}</tbody></table></div>}
  </section>
  <section className="panel quick-panel"><div className="panel-head"><div><h3>Quick access</h3><p>Рабочие разделы</p></div></div><button onClick={()=>go('models')}><div className="quick-icon purple"><Database size={17}/></div><span><b>Каталог моделей</b><small>Метрики и состояние</small></span><ChevronRight size={16}/></button><button onClick={()=>go('access')}><div className="quick-icon green"><Shield size={17}/></div><span><b>Управление доступом</b><small>Разрешения и запросы</small></span><ChevronRight size={16}/></button><button onClick={()=>go('audit')}><div className="quick-icon yellow"><FileText size={17}/></div><span><b>Журнал аудита</b><small>История действий</small></span><ChevronRight size={16}/></button></section>
 </div><div className="page-foot">ML MONITOR <span>·</span> Metrics marked as demo are illustrative and are not connected to live inference telemetry.</div></>
}

function Incidents({user,notify,refresh}:{user:User;notify:(s:string)=>void;refresh:()=>void}) {
 const [items,setItems]=useState<Incident[]>([]),[models,setModels]=useState<Model[]>([]),[loading,setLoading]=useState(true),[modal,setModal]=useState(false),[selected,setSelected]=useState<Incident|null>(null),[filter,setFilter]=useState('all'),[search,setSearch]=useState('')
 const [title,setTitle]=useState(''),[description,setDescription]=useState(''),[type,setType]=useState('data_drift'),[modelId,setModelId]=useState('')
 const load=()=>{setLoading(true);Promise.all([api.get('/api/incidents'),api.get('/api/models')]).then(([a,b])=>{setItems(a.data);setModels(b.data)}).catch(e=>notify(errorMessage(e))).finally(()=>setLoading(false))}
 useEffect(()=>{load()},[])
 const filtered=items.filter(i=>(filter==='all'||i.status===filter)&&(`${i.title} ${i.incident_type} ${i.id}`).toLowerCase().includes(search.toLowerCase()))
 async function create(e:React.FormEvent){e.preventDefault();try{await api.post('/api/incidents',{title,description:description||null,incident_type:type,ml_model_id:modelId?Number(modelId):null});setModal(false);setTitle('');setDescription('');load();refresh();notify('Инцидент создан')}catch(e){notify(errorMessage(e))}}
 async function remove(i:Incident){if(!confirm(`Удалить инцидент «${i.title}»?`))return;try{await api.delete(`/api/incidents/${i.id}`);setSelected(null);load();notify('Инцидент удалён')}catch(e){notify(errorMessage(e))}}
 return <><PageHeading kicker="INCIDENT MANAGEMENT / 02" title="Инциденты" description="Создавайте инциденты и управляйте доступом к принадлежащим вам ресурсам." action={<button className="primary-button" onClick={()=>setModal(true)}><Plus size={16}/> Создать инцидент</button>}/>
 <div className="toolbar"><div className="searchbox"><Search size={16}/><input placeholder="Поиск по инцидентам…" value={search} onChange={e=>setSearch(e.target.value)}/></div><div className="filter-tabs">{[['all','Все'],['open','Открытые'],['investigating','В работе'],['resolved','Решённые']].map(([v,l])=><button className={filter===v?'active':''} onClick={()=>setFilter(v)} key={v}>{l}</button>)}</div></div>
 <section className="panel"><div className="panel-head"><div><h3>Incident register</h3><p>{filtered.length} доступных записей · DAC enforced by API</p></div><span className="panel-chip">YOUR SCOPE</span></div>
 {loading?<div className="empty-state">Загрузка…</div>:filtered.length===0?<div className="empty-state">Инцидентов не найдено</div>:<div className="table-wrap"><table><thead><tr><th>НАЗВАНИЕ</th><th>КАТЕГОРИЯ</th><th>СТАТУС</th><th>ВЛАДЕЛЕЦ</th><th>ДАТА</th><th/></tr></thead><tbody>{filtered.map(i=><tr key={i.id}><td><button className="table-link" onClick={()=>setSelected(i)}><b>#{i.id} {i.title}</b><small>{i.description||'Без описания'}</small></button></td><td>{typeNames[i.incident_type]||i.incident_type}</td><td><span className={`status-pill ${i.status==='resolved'?'ok':'warning'}`}>{statusNames[i.status]||i.status}</span></td><td className="mono">{i.owner_id===user.id?'Вы':`User #${i.owner_id}`}</td><td className="mono">{fmt(i.created_at)}</td><td><button className="icon-button" onClick={()=>setSelected(i)}><ChevronRight size={16}/></button></td></tr>)}</tbody></table></div>}
 </section>
 {modal&&<Modal title="Новый инцидент" close={()=>setModal(false)}><form onSubmit={create}><label className="field-label">НАЗВАНИЕ</label><input className="field" required maxLength={150} value={title} onChange={e=>setTitle(e.target.value)} placeholder="Например, снижение точности модели"/><label className="field-label">ОПИСАНИЕ</label><textarea className="field textarea" value={description} onChange={e=>setDescription(e.target.value)} placeholder="Краткое описание проблемы"/><label className="field-label">ТИП ИНЦИДЕНТА</label><select className="field" value={type} onChange={e=>setType(e.target.value)}>{Object.entries(typeNames).map(([v,l])=><option value={v} key={v}>{l}</option>)}</select><label className="field-label">СВЯЗАННАЯ МОДЕЛЬ</label><select className="field" value={modelId} onChange={e=>setModelId(e.target.value)}><option value="">Не выбрана</option>{models.map(m=><option key={m.id} value={m.id}>{m.name}</option>)}</select><div className="modal-actions"><button type="button" className="outline-button" onClick={()=>setModal(false)}>Отмена</button><button className="primary-button"><Plus size={15}/> Создать</button></div></form></Modal>}
 {selected&&<IncidentDetail incident={selected} user={user} models={models} close={()=>setSelected(null)} notify={notify} onChanged={load} onDelete={()=>remove(selected)}/>}
 </>
}

function IncidentDetail({incident,user,models,close,notify,onChanged,onDelete}:{incident:Incident;user:User;models:Model[];close:()=>void;notify:(s:string)=>void;onChanged:()=>void;onDelete:()=>void}) {
 const [title,setTitle]=useState(incident.title),[description,setDescription]=useState(incident.description||''),[status,setStatus]=useState(incident.status),[perms,setPerms]=useState<Permission[]>([]),[target,setTarget]=useState(''),[rights,setRights]=useState({can_read:true,can_update:false,can_delete:false}),[isBusy,setBusy]=useState(false)
 const [requestLogin,setRequestLogin]=useState(''),[requestMessage,setRequestMessage]=useState(''),[requestRights,setRequestRights]=useState({can_read:true,can_update:false,can_delete:false}),[requestBusy,setRequestBusy]=useState(false)
 const owner=incident.owner_id===user.id
 useEffect(()=>{if(owner)api.get(`/api/incidents/${incident.id}/permissions`).then(r=>setPerms(r.data)).catch(e=>notify(errorMessage(e)))},[incident.id,owner])
 async function save(){setBusy(true);try{await api.patch(`/api/incidents/${incident.id}`,{title,description:description||null,status});notify('Изменения сохранены');onChanged()}catch(e){notify(errorMessage(e))}finally{setBusy(false)}}
 async function grant(e:React.FormEvent){e.preventDefault();try{await api.put(`/api/incidents/${incident.id}/permissions/${target}`,rights);const r=await api.get(`/api/incidents/${incident.id}/permissions`);setPerms(r.data);setTarget('');notify('Разрешения обновлены')}catch(e){notify(errorMessage(e))}}
 async function revoke(id:number){try{await api.delete(`/api/incidents/${incident.id}/permissions/${id}`);setPerms(p=>p.filter(x=>x.user_id!==id));notify('Доступ отозван')}catch(e){notify(errorMessage(e))}}
 async function submitAccessRequest(e:React.FormEvent){e.preventDefault();setRequestBusy(true);try{await api.post(`/api/incidents/${incident.id}/access-requests`,{target_login:requestLogin.trim(),...requestRights,message:requestMessage.trim()||null});notify('Заявка отправлена владельцу');setRequestLogin('');setRequestMessage('');setRequestRights({can_read:true,can_update:false,can_delete:false})}catch(e){notify(errorMessage(e))}finally{setRequestBusy(false)}}
 return <div className="drawer-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)close()}}><aside className="detail-drawer"><div className="drawer-head"><div><div className="eyebrow">INCIDENT / #{incident.id}</div><h2>Карточка инцидента</h2></div><button className="icon-button" onClick={close}><X/></button></div><div className="drawer-body"><div className="detail-meta"><span className={`status-pill ${status==='resolved'?'ok':'warning'}`}>{statusNames[incident.status]||incident.status}</span><span className="mono">Created {fmt(incident.created_at)}</span></div>
 <label className="field-label">НАЗВАНИЕ</label><input className="field" value={title} disabled={!owner} onChange={e=>setTitle(e.target.value)}/><label className="field-label">ОПИСАНИЕ</label><textarea className="field textarea" value={description} disabled={!owner} onChange={e=>setDescription(e.target.value)}/><label className="field-label">СТАТУС</label><select className="field" value={status} disabled={!owner} onChange={e=>setStatus(e.target.value)}><option value="open">Открыт</option><option value="investigating">В работе</option><option value="resolved">Решён</option></select>
 <div className="detail-info"><span>Владелец</span><b>{owner?'Вы':`User #${incident.owner_id}`}</b></div><div className="detail-info"><span>Тип</span><b>{typeNames[incident.incident_type]||incident.incident_type}</b></div><div className="detail-info"><span>ML-модель</span><b>{models.find(m=>m.id===incident.ml_model_id)?.name||'Не указана'}</b></div>
 {owner?<><div className="drawer-divider"/><div className="section-title"><Shield size={16}/> Дискреционные разрешения</div><p className="hint">Только владелец может выдавать и отзывать права доступа к этому инциденту.</p><form onSubmit={grant}><label className="field-label">ID ПОЛЬЗОВАТЕЛЯ</label><input className="field" type="number" min="1" required value={target} onChange={e=>setTarget(e.target.value)} placeholder="Например, 3"/><div className="permission-checks">{[['can_read','Read'],['can_update','Update'],['can_delete','Delete']].map(([k,l])=><label key={k}><input type="checkbox" checked={(rights as any)[k]} onChange={e=>setRights(r=>({...r,[k]:e.target.checked}))}/>{l}</label>)}</div><button className="primary-button full-button"><Plus size={15}/> Сохранить права</button></form><div className="permission-list">{perms.map(p=><div className="permission-row" key={p.id}><div><b>User #{p.user_id}</b><small>{[p.can_read&&'Read',p.can_update&&'Update',p.can_delete&&'Delete'].filter(Boolean).join(' · ')||'Нет разрешений'}</small></div><button className="icon-button danger-hover" onClick={()=>revoke(p.user_id)} title="Отозвать доступ"><Trash2 size={15}/></button></div>)}</div></>:<><div className="info-callout"><LockKeyhole size={16}/> Вы не владелец этого инцидента. Вы можете запросить добавление другого пользователя; права выдаёт только владелец.</div><div className="drawer-divider"/><div className="section-title"><Users size={16}/> Запросить доступ для другого пользователя</div><p className="hint">Укажите логин пользователя, выберите нужные права и при необходимости добавьте комментарий. Заявка поступит владельцу инцидента.</p><form className="access-request-form" onSubmit={submitAccessRequest}><label className="field-label">ЛОГИН ПОЛЬЗОВАТЕЛЯ</label><input className="field" required minLength={3} maxLength={32} value={requestLogin} onChange={e=>setRequestLogin(e.target.value)} placeholder="user.login"/><label className="field-label">ЗАПРАШИВАЕМЫЕ ПРАВА</label><div className="permission-checks">{[['can_read','Read'],['can_update','Update'],['can_delete','Delete']].map(([k,l])=><label key={k}><input type="checkbox" checked={(requestRights as any)[k]} onChange={e=>setRequestRights(r=>({...r,[k]:e.target.checked}))}/>{l}</label>)}</div><label className="field-label">КОММЕНТАРИЙ <span className="muted-inline">(необязательно)</span></label><textarea className="field textarea" maxLength={1000} value={requestMessage} onChange={e=>setRequestMessage(e.target.value)} placeholder="Зачем пользователю нужен доступ?"/><button className="primary-button full-button" disabled={requestBusy||!Object.values(requestRights).some(Boolean)}><Plus size={15}/>{requestBusy?'Отправка…':'Отправить заявку владельцу'}</button></form></>}
 {owner&&<div className="modal-actions"><button className="outline-button" disabled={isBusy} onClick={save}>Сохранить изменения</button><button className="danger-button" onClick={onDelete}><Trash2 size={15}/> Удалить</button></div>}
 </div></aside></div>
}
function Modal({title,close,children}:{title:string;close:()=>void;children:any}){return <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)close()}}><div className="modal"><div className="modal-head"><h2>{title}</h2><button className="icon-button" onClick={close}><X/></button></div>{children}</div></div>}

function Models() {
 const [models,setModels]=useState<Model[]>([]),[selected,setSelected]=useState<Model|null>(null),[error,setError]=useState('')
 useEffect(()=>{api.get('/api/models').then(r=>setModels(r.data)).catch(e=>setError(errorMessage(e)))},[])
 const metrics=(m:Model)=>m.demo_metrics||{}
 return <><PageHeading kicker="MODEL REGISTRY / 03" title="Каталог ML-моделей" description="Информационная витрина моделей и демонстрационные показатели качества. Метрики не подключены к реальному inference." action={<span className="demo-label"><Sparkles size={14}/> DEMO TELEMETRY</span>}/>
 {error&&<div className="error-box">{error}</div>}
 <div className="model-grid">{models.map((m,idx)=>{const mm=metrics(m);const accuracy=Number(mm.accuracy??mm.current_accuracy??[98.4,94.8,91.6,96.2][idx]);const drift=Number(mm.drift_score??mm.drift??[0.12,0.28,0.41,0.18][idx]);return <button className="model-card" key={m.id} onClick={()=>setSelected(m)}><div className="model-card-top"><div className={`model-symbol symbol-${idx%4}`}><Activity size={20}/></div><span className={`status-pill ${m.status==='active'?'ok':'warning'}`}>{m.status}</span></div><h3>{m.name}</h3><p>{m.description}</p><div className="model-metrics"><div><span>ACCURACY</span><b>{accuracy.toFixed(1)}<small>%</small></b></div><div><span>DRIFT SCORE</span><b>{drift.toFixed(2)}</b></div><div><span>LATENCY</span><b>{Number(mm.latency_ms??[42,68,57,39][idx])}<small>ms</small></b></div></div><div className="model-card-foot"><span>MODEL ID / {String(m.id).padStart(3,'0')}</span><span>VIEW DETAILS <ChevronRight size={13}/></span></div></button>})}</div>
 <section className="panel model-overview"><div className="panel-head"><div><h3>Model quality trend</h3><p>Иллюстративная динамика точности для демонстрации интерфейса</p></div><span className="panel-chip">SAMPLE SERIES</span></div><div className="chart-area tall"><ResponsiveContainer width="100%" height="100%"><LineChart data={demoTrend}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#292d34"/><XAxis dataKey="d" axisLine={false} tickLine={false} tick={{fill:'#777f8d',fontSize:11}}/><YAxis domain={[95,100]} axisLine={false} tickLine={false} tick={{fill:'#777f8d',fontSize:11}}/><Tooltip contentStyle={{background:'#191d22',border:'1px solid #343943',borderRadius:8}}/><Line type="monotone" dataKey="v" name="Accuracy %" stroke="#3bc7a3" strokeWidth={2.5} dot={false} activeDot={{r:5}}/></LineChart></ResponsiveContainer></div></section>
 {selected&&<div className="drawer-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setSelected(null)}}><aside className="detail-drawer"><div className="drawer-head"><div><div className="eyebrow">MODEL PROFILE / #{selected.id}</div><h2>{selected.name}</h2></div><button className="icon-button" onClick={()=>setSelected(null)}><X/></button></div><div className="drawer-body"><div className="info-callout"><Sparkles size={16}/> Все показатели ниже — демонстрационные данные, не live telemetry.</div><p className="model-description">{selected.description}</p><div className="detail-info"><span>Назначение</span><b>{selected.purpose}</b></div><div className="detail-info"><span>Статус</span><b>{selected.status}</b></div><div className="detail-info"><span>Последнее обновление метрик</span><b>{fmt(selected.metrics_updated_at)}</b></div><div className="section-title"><Gauge size={16}/> Quality indicators</div><div className="demo-gauges">{[['Accuracy','97.8%'],['Precision','96.2%'],['Recall','95.4%'],['F1-score','95.8%']].map(([l,v],i)=><div className="gauge-card" key={l}><span>{l}</span><b style={{color:colors[i]}}>{v}</b><div className="gauge-track"><i style={{width:v}}/></div></div>)}</div><div className="section-title"><Activity size={16}/> Performance history</div><div className="chart-area tall"><ResponsiveContainer width="100%" height="100%"><AreaChart data={demoTrend}><defs><linearGradient id="areaMint" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#3bc7a3" stopOpacity={.3}/><stop offset="100%" stopColor="#3bc7a3" stopOpacity={0}/></linearGradient></defs><XAxis dataKey="d" hide/><YAxis domain={[95,100]} hide/><Tooltip contentStyle={{background:'#191d22',border:'1px solid #343943'}}/><Area type="monotone" dataKey="v" stroke="#3bc7a3" fill="url(#areaMint)"/></AreaChart></ResponsiveContainer></div></div></aside></div>}
 </>}
function Access({user,notify}:{user:User;notify:(s:string)=>void}) {
 const [incidents,setIncidents]=useState<Incident[]>([]),[requests,setRequests]=useState<AccessRequest[]>([]),[selected,setSelected]=useState<number|''>(''),[perms,setPerms]=useState<Permission[]>([]),[loading,setLoading]=useState(true)
 const [requestIncidentId,setRequestIncidentId]=useState(''),[targetLogin,setTargetLogin]=useState(''),[requestMessage,setRequestMessage]=useState('')
 const [requestRights,setRequestRights]=useState({can_read:true,can_update:false,can_delete:false}),[sending,setSending]=useState(false)
 useEffect(()=>{api.get('/api/incidents').then(r=>setIncidents(r.data)).catch(e=>notify(errorMessage(e))).finally(()=>setLoading(false))},[])
 const owned=incidents.filter(i=>i.owner_id===user.id)
 useEffect(()=>{if(!selected){setPerms([]);setRequests([]);return}Promise.all([api.get(`/api/incidents/${selected}/permissions`),api.get(`/api/incidents/${selected}/access-requests`)]).then(([p,r])=>{setPerms(p.data);setRequests(r.data)}).catch(e=>notify(errorMessage(e)))},[selected])
 async function submitRequest(e:React.FormEvent){e.preventDefault();setSending(true);try{await api.post(`/api/incidents/${requestIncidentId}/access-requests`,{target_login:targetLogin,...requestRights,message:requestMessage.trim()||null});notify('Заявка отправлена владельцу');setTargetLogin('');setRequestMessage('');setRequestRights({can_read:true,can_update:false,can_delete:false})}catch(e){notify(errorMessage(e))}finally{setSending(false)}}
 async function decision(id:number,decision:'approved'|'rejected'){try{await api.post(`/api/incidents/${selected}/access-requests/${id}/decision`,{decision});const r=await api.get(`/api/incidents/${selected}/access-requests`);setRequests(r.data);notify(decision==='approved'?'Запрос одобрен':'Запрос отклонён')}catch(e){notify(errorMessage(e))}}
 return <><PageHeading kicker="ACCESS CONTROL / 04" title="Управление доступом" description="Владелец ресурса управляет индивидуальными разрешениями пользователей (DAC)."/>
 <div className="info-callout access-callout"><ShieldCheck size={17}/> <span><b>Discretionary Access Control.</b> Владелец инцидента может назначать Read, Update и Delete. Любой пользователь, у которого уже есть хотя бы одно из этих прав, может запросить доступ для другого пользователя. Решение принимает только владелец.</span></div>
 <section className="panel access-panel request-create-panel"><div className="panel-head"><div><h3>Запросить доступ для другого пользователя</h3><p>Укажите ID инцидента, логин пользователя и необходимые разрешения. Заявка поступит владельцу.</p></div><span className="panel-chip">ACCESS REQUEST</span></div>
 <form onSubmit={submitRequest} className="access-request-form"><div className="request-fields"><div><label className="field-label">ID ИНЦИДЕНТА</label><input className="field" type="number" min="1" required value={requestIncidentId} onChange={e=>setRequestIncidentId(e.target.value)} placeholder="Например, 12"/></div><div><label className="field-label">ЛОГИН ПОЛЬЗОВАТЕЛЯ</label><input className="field" required minLength={3} maxLength={32} value={targetLogin} onChange={e=>setTargetLogin(e.target.value)} placeholder="user.login"/></div></div>
 <label className="field-label">ЗАПРАШИВАЕМЫЕ ПРАВА</label><div className="permission-checks">{[['can_read','Read'],['can_update','Update'],['can_delete','Delete']].map(([k,l])=><label key={k}><input type="checkbox" checked={(requestRights as any)[k]} onChange={e=>setRequestRights(r=>({...r,[k]:e.target.checked}))}/>{l}</label>)}</div>
 <label className="field-label">КОММЕНТАРИЙ <span className="muted-inline">(необязательно)</span></label><textarea className="field textarea" maxLength={1000} value={requestMessage} onChange={e=>setRequestMessage(e.target.value)} placeholder="Объясните, зачем пользователю нужен доступ…"/>
 <button className="primary-button" disabled={sending||!Object.values(requestRights).some(Boolean)}><Plus size={15}/>{sending?'Отправка…':'Отправить заявку владельцу'}</button></form>
 <p className="hint request-security-note">Отправить заявку может пользователь с любым существующим разрешением на этот инцидент. Пользователь без прав и владелец не могут отправить такую заявку. Выдавать права самостоятельно может только владелец.</p></section>
 <section className="panel access-panel"><div className="panel-head"><div><h3>Ресурсы под вашим управлением</h3><p>Выберите принадлежащий вам инцидент</p></div><span className="panel-chip">{owned.length} OWNED</span></div>
 {loading?<div className="empty-state">Загрузка…</div>:owned.length===0?<div className="empty-state">У вас пока нет собственных инцидентов.</div>:<><select className="field select-incident" value={selected} onChange={e=>setSelected(e.target.value?Number(e.target.value):'')}><option value="">Выберите инцидент…</option>{owned.map(i=><option key={i.id} value={i.id}>#{i.id} — {i.title}</option>)}</select>
 {selected&&<><div className="section-title"><Users size={16}/> Назначенные разрешения</div>{perms.length===0?<div className="empty-state compact">Пока никому не выданы разрешения.</div>:<div className="permission-list">{perms.map(p=><div className="permission-row" key={p.id}><div><b>User #{p.user_id}</b><small>{[p.can_read&&'Read',p.can_update&&'Update',p.can_delete&&'Delete'].filter(Boolean).join(' · ')||'No permissions'}</small></div><span className="status-pill ok">ACTIVE</span></div>)}</div>}
 <div className="drawer-divider"/><div className="section-title"><Clock3 size={16}/> Запросы на доступ</div>{requests.length===0?<div className="empty-state compact">Запросов пока нет.</div>:requests.map(r=><div className="request-row" key={r.id}><div><b>Request #{r.id} · User #{r.requester_id} → User #{r.target_user_id}</b><small>{[r.can_read&&'Read',r.can_update&&'Update',r.can_delete&&'Delete'].filter(Boolean).join(' · ')} · {fmt(r.created_at)}</small>{r.message&&<p>{r.message}</p>}</div><div className="request-actions">{r.status==='pending'?<><button className="approve-button" onClick={()=>decision(r.id,'approved')}><Check size={14}/> Одобрить</button><button className="reject-button" onClick={()=>decision(r.id,'rejected')}>Отклонить</button></>:<span className={`status-pill ${r.status==='approved'?'ok':'danger'}`}>{r.status}</span>}</div></div>)}</>}
 </>}
 </section></>
}
function AuditPage({notify}:{notify:(s:string)=>void}) {
 const [logs,setLogs]=useState<Audit[]>([]),[loading,setLoading]=useState(true)
 useEffect(()=>{api.get('/api/audit?limit=100').then(r=>setLogs(r.data)).catch(e=>notify(errorMessage(e))).finally(()=>setLoading(false))},[])
 return <><PageHeading kicker="SECURITY EVENTS / 05" title="Журнал аудита" description="История действий, выполненных вами. Доступ к записям ограничивается серверной политикой."/><section className="panel"><div className="panel-head"><div><h3>Audit trail</h3><p>{logs.length} событий в доступной области</p></div><span className="panel-chip">IMMUTABLE EVENTS</span></div>{loading?<div className="empty-state">Загрузка…</div>:logs.length===0?<div className="empty-state">Событий пока нет.</div>:<div className="table-wrap"><table><thead><tr><th>ВРЕМЯ</th><th>СОБЫТИЕ</th><th>INCIDENT</th><th>ACTOR</th><th>DETAILS</th></tr></thead><tbody>{logs.map(l=><tr key={l.id}><td className="mono">{fmt(l.created_at)}</td><td><span className="event-name">{l.action}</span></td><td>{l.incident_id?`#${l.incident_id}`:'—'}</td><td>{l.actor_id?`User #${l.actor_id}`:'System'}</td><td><code>{JSON.stringify(l.details)}</code></td></tr>)}</tbody></table></div>}</section></>
}

export default App;
