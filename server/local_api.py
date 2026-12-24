from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
from pathlib import Path
import json,secrets

DASHBOARD=r'''<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EVOLVE 0.5</title><style>
*{box-sizing:border-box}body{margin:0;background:#080d17;color:#e8eefc;font:15px Tahoma,Arial}main{max-width:820px;margin:auto;padding:16px}.card{background:#121b2c;border:1px solid #2b3c58;border-radius:16px;padding:15px;margin:12px 0}h1{color:#9bc5ff;margin:0}.muted{color:#9aabc5;font-size:13px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.stat{background:#0b1423;padding:10px;border-radius:10px}.stat b{display:block;color:#9bc5ff;font-size:21px}input,textarea,button,select{width:100%;padding:12px;border-radius:10px;border:1px solid #344966;background:#0a1322;color:#fff;font:inherit;margin:5px 0}textarea{min-height:75px}button{background:#245ba9;border:0;font-weight:bold}.secondary{background:#30415c}.msg{padding:11px;margin:8px 0;background:#1a2940;border-radius:11px;white-space:pre-wrap;line-height:1.8}.user{border-right:3px solid #77aaff}.bot{border-right:3px solid #55c99b}.item{padding:10px;border-bottom:1px solid #34445c;line-height:1.7}.actions{display:flex;gap:7px}.actions button{flex:1}.ok{color:#74dfaa}.warn{color:#f3c76d}@media(max-width:480px){main{padding:9px}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style></head><body><main>
<div class="card"><h1>EVOLVE</h1><p class="muted">هسته شناختی محلی · نسخه 0.5.0</p><div id="state" class="ok">آماده اتصال</div><div class="grid" id="stats"></div></div>
<div class="card"><b>کلید دسترسی</b><p class="muted">توکن data/access_token.txt را وارد کن؛ در همین نشست مرورگر نگهداری می‌شود.</p><input id="token" type="password" placeholder="Access token"><button onclick="connect()">اتصال و دریافت وضعیت</button></div>
<div class="card"><b>گفت‌وگو</b><div id="messages"></div><textarea id="message" placeholder="پیامت را بنویس..."></textarea><button onclick="send()">ارسال پیام</button></div>
<div class="card"><b>ثبت دانش</b><input id="ktitle" placeholder="عنوان دانش"><textarea id="kcontent" placeholder="محتوا و منبع/توضیح را وارد کن"></textarea><button onclick="addKnowledge()">ثبت به‌عنوان تأییدنشده</button><button class="secondary" onclick="loadKnowledge()">نمایش دانش‌ها و بررسی</button><div id="knowledge"></div></div>
<div class="card"><b>اصلاح پاسخ EVOLVE</b><p class="muted">پیام اصلی، پاسخ اشتباه و اصلاح درست را ثبت کن. اصلاح تا تأیید تو وارد پاسخ‌گویی نمی‌شود.</p><textarea id="fmessage" placeholder="پیام اصلی کاربر"></textarea><textarea id="fbad" placeholder="پاسخ اشتباه EVOLVE"></textarea><textarea id="fcorrect" placeholder="پاسخ اصلاح‌شده"></textarea><button onclick="feedback()">ثبت اصلاح برای بررسی</button><button class="secondary" onclick="loadFeedback()">نمایش اصلاحات در انتظار</button><div id="feedbacks"></div></div>
<div class="card"><b>نمونه‌های آموزشی</b><input id="cprompt" placeholder="ورودی آموزشی"><textarea id="cexpected" placeholder="پاسخ مورد انتظار"></textarea><button onclick="candidate()">ثبت نمونه آموزشی</button><button class="secondary" onclick="loadCandidates()">نمایش نمونه‌ها</button><div id="candidates"></div></div>

<div class="card"><b>اتصال مدل زبانی محلی (اختیاری)</b><p class="muted">برای نمونه Ollama باید خودش روی همین گوشی یا دستگاه داخل شبکه اجرا شود. EVOLVE مدل را همراه ندارد. تنظیمات پیش‌فرض خاموش است.</p>
<select id="provider"><option value="llama_cpp">llama.cpp Server</option><option value="ollama">Ollama</option><option value="openai_compatible">OpenAI-compatible</option></select>
<input id="modelurl" placeholder="llama.cpp: http://127.0.0.1:8080 | Ollama: http://127.0.0.1:11434">
<input id="modelname" placeholder="نام دقیق مدل نصب‌شده">
<input id="modelkey" type="password" placeholder="API Key (اختیاری؛ فقط برای سرویس‌های نیازمند کلید)">
<label><input id="modelenabled" type="checkbox" style="width:auto"> فعال‌سازی مدل</label>
<div class="actions"><button onclick="saveModel()">ذخیره تنظیمات مدل</button><button class="secondary" onclick="probeModel()">آزمایش اتصال و کشف مدل</button></div><div id="modelstate" class="muted"></div></div>
<div class="card"><b>آموزش از فایل متنی</b><p class="muted">فعلاً فایل‌های TXT، MD، JSON و CSV پشتیبانی می‌شوند. محتوا ابتدا تأییدنشده ذخیره می‌شود.</p>
<input id="docname" placeholder="نام فایل، مثل notes.txt"><textarea id="doccontent" placeholder="محتوای فایل را اینجا قرار بده"></textarea><button onclick="ingestDoc()">ثبت فایل آموزشی</button></div>
<div class="card"><b>حافظه</b><input id="query" placeholder="عبارت جست‌وجو"><button onclick="memory()">جست‌وجو</button><div id="memresults"></div></div>
<script>
const $=id=>document.getElementById(id);let lastAnswer='';
function tok(){return $('token').value.trim()}
function apiBase(){return window.location.origin}
async function request(path,method='GET',body=null){
 const ctl=new AbortController(); const timer=setTimeout(()=>ctl.abort(),50000);
 try{
  const headers={'Authorization':'Bearer '+tok(),'Accept':'application/json'};
  if(body!==null) headers['Content-Type']='application/json';
  const response=await fetch(apiBase()+path,{method,headers,body:body===null?undefined:JSON.stringify(body),cache:'no-store',signal:ctl.signal});
  const raw=await response.text(); let data={};
  try{data=raw?JSON.parse(raw):{}}catch(_){throw Error('پاسخ سرور JSON معتبر نیست؛ کد '+response.status)}
  if(!response.ok) throw Error((data.error||'HTTP '+response.status)+' · '+response.status);
  return data;
 }catch(e){
  if(e.name==='AbortError') throw Error('مهلت اتصال تمام شد؛ اجرای سرور و پورت 8765 را بررسی کن');
  if(e instanceof TypeError) throw Error('ارتباط مرورگر با سرور برقرار نشد. سرور Termux باید روشن باشد؛ صفحه را تازه‌سازی کن.');
  throw e;
 }finally{clearTimeout(timer)}
}
function show(id,s){$(id).textContent=s}
function addMsg(s,who){let e=document.createElement('div');e.className='msg '+who;e.textContent=s;$('messages').appendChild(e);$('messages').scrollTop=$('messages').scrollHeight}
function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
async function connect(){try{let d=await request('/status');$('state').textContent='متصل به مغز محلی';sessionStorage.setItem('evolve_token',tok());$('stats').innerHTML=Object.entries(d.counts).map(([k,v])=>'<div class="stat"><b>'+v+'</b><span class="muted">'+k+'</span></div>').join('');}catch(e){show('state','خطا: '+e.message)}}
async function send(){let m=$('message').value.trim();if(!m)return;addMsg(m,'user');$('message').value='';try{let d=await request('/chat','POST',{message:m});lastAnswer=d.reply;addMsg(d.reply+'\n\nاطمینان: '+d.confidence+' | حالت: '+d.mode,'bot');await connect()}catch(e){addMsg('خطا: '+e.message,'bot')}}
async function addKnowledge(){try{let d=await request('/knowledge','POST',{title:$('ktitle').value,content:$('kcontent').value});show('state','دانش ثبت شد؛ شناسه '+d.id+' · وضعیت: '+d.status);$('ktitle').value='';$('kcontent').value='';await connect()}catch(e){show('state','خطا: '+e.message)}}
async function loadKnowledge(){try{let d=await request('/knowledge');$('knowledge').innerHTML=d.items.map(x=>'<div class="item"><b>'+esc(x.title)+'</b><p>'+esc(x.content)+'</p><small>'+esc(x.status)+' · #'+x.id+'</small><div class="actions"><button onclick="reviewKnowledge('+x.id+',\'verified\')">تأیید</button><button class="secondary" onclick="reviewKnowledge('+x.id+',\'rejected\')">رد</button></div></div>').join('')||'دانشی ثبت نشده است'}catch(e){show('state',e.message)}}
async function reviewKnowledge(id,status){try{await request('/knowledge/review','POST',{id,status});await loadKnowledge();await connect()}catch(e){show('state',e.message)}}
async function feedback(){try{let d=await request('/feedback','POST',{message:$('fmessage').value,bad_answer:$('fbad').value,correction:$('fcorrect').value});show('state','اصلاح ثبت شد؛ شناسه '+d.id);await connect()}catch(e){show('state',e.message)}}
async function loadFeedback(){try{let d=await request('/feedback');$('feedbacks').innerHTML=d.items.map(x=>'<div class="item">پیام: '+esc(x.user_message)+'<br>اصلاح: '+esc(x.correction)+'<br><small>#'+x.id+' · '+esc(x.status)+'</small><div class="actions"><button onclick="reviewFeedback('+x.id+',\'approved\')">تأیید</button><button class="secondary" onclick="reviewFeedback('+x.id+',\'rejected\')">رد</button></div></div>').join('')||'اصلاحی نیست'}catch(e){show('state',e.message)}}
async function reviewFeedback(id,status){try{await request('/feedback/review','POST',{id,status});await loadFeedback();await connect()}catch(e){show('state',e.message)}}
async function candidate(){try{let d=await request('/training-candidate','POST',{prompt:$('cprompt').value,expected_answer:$('cexpected').value});show('state','نمونه آموزشی ثبت شد؛ #'+d.id);await connect()}catch(e){show('state',e.message)}}
async function loadCandidates(){try{let d=await request('/training-candidates');$('candidates').innerHTML=d.items.map(x=>'<div class="item"><b>'+esc(x.prompt)+'</b><p>'+esc(x.expected)+'</p><small>'+esc(x.status)+' · #'+x.id+'</small><div class="actions"><button onclick="reviewCandidate('+x.id+',\'approved\')">تأیید</button><button class="secondary" onclick="reviewCandidate('+x.id+',\'rejected\')">رد</button></div></div>').join('')||'نمونه‌ای نیست'}catch(e){show('state',e.message)}}
async function reviewCandidate(id,status){try{await request('/training-candidates/review','POST',{id,status});await loadCandidates();await connect()}catch(e){show('state',e.message)}}

async function saveModel(){try{let provider=$('provider').value;let fallback=provider==='ollama'?'http://127.0.0.1:11434':'http://127.0.0.1:8080';let model=$('modelname').value.trim();if($('modelenabled').checked&&!model)throw Error('نام دقیق مدل را وارد کن');let d=await request('/model/config','POST',{provider,base_url:$('modelurl').value.trim()||fallback,model,api_key:$('modelkey').value,enabled:$('modelenabled').checked});show('modelstate','تنظیمات ذخیره شد: '+JSON.stringify(d));await connect()}catch(e){show('modelstate','خطا: '+e.message)}}
async function probeModel(){try{let provider=$('provider').value;let fallback=provider==='ollama'?'http://127.0.0.1:11434':'http://127.0.0.1:8080';await request('/model/config','POST',{provider,base_url:$('modelurl').value.trim()||fallback,model:$('modelname').value.trim()||'local-model',enabled:false});let r=await request('/model/probe');show('modelstate','اتصال موفق؛ مدل‌ها: '+(r.models.join(', ')||'فهرست خالی'));if(r.models.length&&!$('modelname').value.trim())$('modelname').value=r.models[0]}catch(e){show('modelstate','اتصال برقرار نشد: '+e.message)}}
async function ingestDoc(){try{let d=await request('/documents','POST',{filename:$('docname').value,content:$('doccontent').value});show('state','فایل ثبت شد؛ '+d.chunks+' بخش · نیازمند تأیید');$('doccontent').value='';await connect()}catch(e){show('state','خطا: '+e.message)}}
async function memory(){try{let d=await request('/memory?query='+encodeURIComponent($('query').value));$('memresults').innerHTML=d.items.map(x=>'<div class="item"><small>'+esc(x.type)+' · امتیاز '+x.score+'</small><p>'+esc(x.content||x.title||x.answer||'')+'</p></div>').join('')||'مورد مرتبطی پیدا نشد'}catch(e){show('state',e.message)}}
$('token').value=sessionStorage.getItem('evolve_token')||'';
</script></main></body></html>'''

class EvolveHandler(BaseHTTPRequestHandler):
    brain=None; token=None; max_bytes=1048576
    def log_message(self,fmt,*args): print('[API]',fmt%args)
    def send_json(self,code,data):
        raw=json.dumps(data,ensure_ascii=False).encode('utf-8'); self.send_response(code); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(raw))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(raw)
    def authorized(self):
        h=self.headers.get('Authorization',''); supplied=h[7:].strip() if h.startswith('Bearer ') else ''
        return bool(supplied) and secrets.compare_digest(supplied,self.token)
    def body(self):
        length=int(self.headers.get('Content-Length','0'))
        if length<1 or length>self.max_bytes: raise ValueError('invalid_or_oversized_body')
        data=json.loads(self.rfile.read(length).decode('utf-8'))
        if not isinstance(data,dict): raise ValueError('json_object_required')
        return data
    def do_GET(self):
        p=urlparse(self.path)
        if p.path=='/':
            raw=DASHBOARD.encode(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(raw))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(raw); return
        if p.path=='/favicon.ico': self.send_response(204); self.end_headers(); return
        if p.path=='/health': return self.send_json(200,{'ok':True,'service':'EVOLVE','version':'0.5.0'})
        if not self.authorized(): return self.send_json(401,{'error':'unauthorized'})
        if p.path=='/status': return self.send_json(200,self.brain.status())
        if p.path=='/model/config': return self.send_json(200,self.brain.model_status())
        if p.path=='/model/models':
            try: return self.send_json(200,self.brain.list_models())
            except Exception as e: return self.send_json(502,{'error':str(e)})
        if p.path=='/model/probe':
            try: return self.send_json(200,self.brain.probe_model())
            except Exception as e: return self.send_json(502,{'error':str(e)})
        if p.path=='/memory':
            q=parse_qs(p.query).get('query',[''])[0]; return self.send_json(200,{'items':self.brain.memory.search(q,limit=20)})
        if p.path=='/knowledge': return self.send_json(200,{'items':self.brain.memory.list_knowledge()})
        if p.path=='/feedback': return self.send_json(200,{'items':self.brain.memory.list_feedback('pending_review')})
        if p.path=='/training-candidates': return self.send_json(200,{'items':self.brain.memory.list_candidates()})
        return self.send_json(404,{'error':'not_found'})
    def do_POST(self):
        if not self.authorized(): return self.send_json(401,{'error':'unauthorized'})
        try:
            d=self.body(); path=urlparse(self.path).path
            if path=='/model/config':
                try:
                    return self.send_json(200,self.brain.configure_model(d))
                except ValueError as e:
                    return self.send_json(400,{'error':str(e),'hint':'آدرس سرویس و نام دقیق مدل را وارد کن.'})
            if path=='/documents':
                return self.send_json(201,self.brain.documents.ingest_text(d.get('filename',''),d.get('content','')))
            if path=='/chat':
                m=d.get('message','')
                if not isinstance(m,str) or not m.strip(): return self.send_json(400,{'error':'message_required'})
                return self.send_json(200,self.brain.chat(m))
            if path=='/experience': return self.send_json(201,self.brain.learning.learn_experience(d.get('content',''),d.get('outcome','')))
            if path=='/knowledge': return self.send_json(201,self.brain.knowledge.add(d.get('title',''),d.get('content','')))
            if path=='/knowledge/review': return self.send_json(200,self.brain.knowledge.review(d.get('id'),d.get('status')))
            if path=='/feedback': return self.send_json(201,self.brain.learning.submit_feedback(d.get('message',''),d.get('bad_answer',''),d.get('correction','')))
            if path=='/feedback/review': return self.send_json(200,{'updated':self.brain.memory.review_feedback(d.get('id'),d.get('status'))})
            if path=='/training-candidate': return self.send_json(201,self.brain.neural.add_candidate(d.get('prompt',''),d.get('expected_answer','')))
            if path=='/training-candidates/review': return self.send_json(200,self.brain.neural.review(d.get('id'),d.get('status')))
            if path=='/plan':
                goal=d.get('goal','')
                if not isinstance(goal,str) or not goal.strip(): return self.send_json(400,{'error':'goal_required'})
                return self.send_json(200,self.brain.planner.make_plan(goal))
            return self.send_json(404,{'error':'not_found'})
        except (ValueError,TypeError,KeyError) as e: return self.send_json(400,{'error':str(e)})
        except Exception as e:
            print('[ERROR]',repr(e)); return self.send_json(500,{'error':'internal_error'})

def run_server(brain,host,port,max_bytes):
    token_file=Path(__file__).resolve().parents[1]/'data'/'access_token.txt'; token_file.parent.mkdir(exist_ok=True)
    if token_file.exists(): token=token_file.read_text(encoding='utf-8').strip()
    else: token=secrets.token_urlsafe(32); token_file.write_text(token,encoding='utf-8')
    token_file.chmod(0o600); EvolveHandler.brain=brain; EvolveHandler.token=token; EvolveHandler.max_bytes=max_bytes
    server=ThreadingHTTPServer((host,port),EvolveHandler); print('API token saved to data/access_token.txt (keep it private).'); print(f'Dashboard: http://{host}:{port}/')
    try: server.serve_forever()
    except KeyboardInterrupt: print('\\nStopping EVOLVE...')
    finally: server.server_close()
