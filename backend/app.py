import os, re, sqlite3, secrets, hashlib, hmac, json, time
from collections import defaultdict, deque
from pathlib import Path
from contextlib import contextmanager
from fastapi import FastAPI, Request, HTTPException, Response
import pandas as pd
from predict import predict, load
ROOT=Path(__file__).parent
DATABASE_URL=os.getenv('DATABASE_URL','').strip()
PG=DATABASE_URL.startswith(('postgres://','postgresql://'))  # Postgres in production, SQLite for local development
DB=os.environ.get('SD_DB',str(ROOT/'app.db'))
if PG:
    import psycopg
    from psycopg.rows import dict_row
    INTEGRITY_ERRORS=(psycopg.IntegrityError,)
else:
    Path(DB).parent.mkdir(parents=True,exist_ok=True)
    INTEGRITY_ERRORS=(sqlite3.IntegrityError,)
SECURE_COOKIE=os.getenv('SD_SECURE_COOKIE')=='1'
app=FastAPI(title='ShasthyaDrishti Research API', version='1.2.0', docs_url='/api/docs', redoc_url=None, openapi_url='/api/openapi.json')
MODEL_VERSION='phase16g'
REGISTRY=json.loads((ROOT/'reports/model_registry.json').read_text())
EMAIL=re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
LOGIN_LIMIT, LOGIN_WINDOW = 5, 900  # failed sign-ins allowed per client address and email within 15 minutes
FAILED=defaultdict(deque)
class Conn:
    """Thin wrapper so the same '?'-style SQL runs on SQLite and Postgres."""
    def __init__(self,c): self.c=c
    def execute(self,sql,params=()):
        if PG: return self.c.execute(sql.replace('?','%s'),params or None)
        return self.c.execute(sql,params)
@contextmanager
def db():
    if PG: c=psycopg.connect(DATABASE_URL,row_factory=dict_row,connect_timeout=10)
    else: c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON')
    try:
        yield Conn(c); c.commit()
    finally: c.close()
ID='SERIAL PRIMARY KEY' if PG else 'INTEGER PRIMARY KEY'
NOW="to_char(now() AT TIME ZONE 'utc','YYYY-MM-DD HH24:MI:SS')" if PG else 'CURRENT_TIMESTAMP'
with db() as c:
    c.execute(f'CREATE TABLE IF NOT EXISTS users(id {ID},name TEXT,email TEXT UNIQUE,password TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,expires BIGINT)')
    c.execute(f'CREATE TABLE IF NOT EXISTS screenings(id {ID},user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,created TEXT DEFAULT ({NOW}),mode TEXT,result TEXT)')
def password_hash(p,salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+':'+hashlib.scrypt(p.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
DUMMY_HASH=password_hash(secrets.token_hex(16))  # checked for unknown emails so response time does not reveal which emails are registered
def too_many_failures(key):
    q=FAILED[key]; now=time.time()
    while q and q[0]<now-LOGIN_WINDOW: q.popleft()
    if not q: FAILED.pop(key,None)
    return len(q)>=LOGIN_LIMIT
def user(request,required=True):
    token=request.cookies.get('sd_session','')
    with db() as c: u=c.execute('SELECT users.id,name,email FROM users JOIN sessions ON users.id=sessions.user_id WHERE token=? AND expires>?',(hashlib.sha256(token.encode()).hexdigest(),int(time.time()))).fetchone()
    if not u and required: raise HTTPException(401,'Please sign in to continue.')
    return dict(u) if u else None
def session(response,uid):
    token=secrets.token_urlsafe(32)
    with db() as c:
        c.execute('DELETE FROM sessions WHERE expires<=?',(int(time.time()),))  # remove expired sessions
        c.execute('INSERT INTO sessions(token,user_id,expires) VALUES(?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),uid,int(time.time()+86400)))
    response.set_cookie('sd_session',token,httponly=True,samesite='strict',secure=SECURE_COOKIE,max_age=86400)
@app.middleware('http')
async def security(request,call_next):
    if request.method not in ('GET','HEAD','OPTIONS') and request.headers.get('sec-fetch-site')=='cross-site': return Response(status_code=403)
    r=await call_next(request); r.headers['X-Content-Type-Options']='nosniff'; r.headers['X-Frame-Options']='DENY'; r.headers['Cache-Control']='no-store'; return r
@app.post('/api/register')
def register(data:dict,response:Response):
    name=str(data.get('name','')).strip(); email=str(data.get('email','')).strip().lower(); p=str(data.get('password',''))
    if not 1<=len(name)<=80 or not EMAIL.match(email) or len(email)>254 or not 8<=len(p)<=128: raise HTTPException(400,'Please enter your name, a valid email address and a password of at least 8 characters.')
    try:
        with db() as c: uid=c.execute('INSERT INTO users(name,email,password) VALUES(?,?,?) RETURNING id',(name,email,password_hash(p))).fetchone()['id']
    except INTEGRITY_ERRORS: raise HTTPException(409,'An account with this email already exists. Please sign in.')
    session(response,uid); return {'name':name,'email':email}
@app.post('/api/login')
def login(data:dict,request:Request,response:Response):
    email=str(data.get('email','')).strip().lower(); p=str(data.get('password',''))
    key=(request.client.host if request.client else '',email)
    if too_many_failures(key): raise HTTPException(429,'Too many failed sign-in attempts. Try again in 15 minutes.')
    with db() as c: u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
    stored=u['password'] if u else DUMMY_HASH
    match=hmac.compare_digest(password_hash(p[:128],stored.split(':')[0]),stored)  # always hash, even for unknown emails
    if not u or len(p)>128 or not match:
        FAILED[key].append(time.time()); raise HTTPException(401,'Invalid email or password.')
    FAILED.pop(key,None); session(response,u['id']); return {'name':u['name'],'email':u['email']}
@app.post('/api/logout')
def logout(request:Request,response:Response):
    with db() as c: c.execute('DELETE FROM sessions WHERE token=?',(hashlib.sha256(request.cookies.get('sd_session','').encode()).hexdigest(),))
    response.delete_cookie('sd_session',httponly=True,samesite='strict',secure=SECURE_COOKIE); return {'ok':True}
@app.get('/api/me')
def me(request:Request): return user(request,False)
@app.patch('/api/me')
def profile(data:dict,request:Request):
    u=user(request); name=str(data.get('name','')).strip()
    if not 1<=len(name)<=80: raise HTTPException(400,'Invalid name.')
    with db() as c: c.execute('UPDATE users SET name=? WHERE id=?',(name,u['id']))
    return {'name':name,'email':u['email']}
@app.delete('/api/me')
def delete_account(request:Request,response:Response):
    u=user(request)
    with db() as c: c.execute('DELETE FROM users WHERE id=?',(u['id'],))
    response.delete_cookie('sd_session',httponly=True,samesite='strict',secure=SECURE_COOKIE); return {'ok':True}
@app.post('/api/screen')
def screen(data:dict,request:Request):
    mode=data.get('mode'); u=user(request,False)
    if mode not in ('quick','detailed'): raise HTTPException(400,'Invalid mode.')
    if mode=='detailed' and not u: raise HTTPException(401,'Please sign in to take the detailed health check.')
    if data.get('consent') is not True: raise HTTPException(400,'Please confirm that you understand this is a screening, not a diagnosis.')
    if mode=='detailed' and data.get('glucose_confirmed') is not True: raise HTTPException(400,'Please confirm your blood glucose reading is in mmol/L.')
    patient=data.get('patient',{}); results=[]
    if not isinstance(patient,dict): raise HTTPException(400,'Some answers are missing or invalid. Please check the form.')
    try:
        for disease in ('diabetic','hypertensive'):
            r=predict(patient,disease,mode); results.append(r)
    except ValueError as e: raise HTTPException(400,str(e))
    except (TypeError,KeyError,AttributeError): raise HTTPException(400,'Some answers are missing or invalid. Please check the form.')  # never show raw Python errors
    result={'mode':mode,'model_version':MODEL_VERSION,'results':results,'saved':bool(u and data.get('save') is True)}
    if result['saved']:
        with db() as c: result['id']=c.execute('INSERT INTO screenings(user_id,mode,result) VALUES(?,?,?) RETURNING id',(u['id'],mode,json.dumps(result))).fetchone()['id']
    return result
@app.get('/api/history')
def history(request:Request):
    u=user(request)
    with db() as c: return [dict(id=r['id'],created=r['created'],**json.loads(r['result'])) for r in c.execute('SELECT * FROM screenings WHERE user_id=? ORDER BY id DESC',(u['id'],)).fetchall()]
@app.delete('/api/history/{id}')
def remove(id:int,request:Request):
    u=user(request)
    with db() as c:
        if not c.execute('DELETE FROM screenings WHERE id=? AND user_id=?',(id,u['id'])).rowcount: raise HTTPException(404,'Result not found.')
    return {'ok':True}
@app.get('/api/models')
def models():
    return {'model_version':MODEL_VERSION,'research_only':True,'models':REGISTRY,'validation_note':'Historical evaluation reused; nested threshold validation is not independent external validation.'}
for name in REGISTRY: load(name)  # fail fast at startup if any model artifact is missing or incompatible
RESEARCH={'model_version':MODEL_VERSION,'nested_validation':{k:v['nested_validation'] for k,v in REGISTRY.items()},'metrics':pd.read_csv(ROOT/'reports/verified_metrics.csv').to_dict('records'),'importance':pd.read_csv(ROOT/'research/16d/importance.csv').to_dict('records'),'fairness':pd.read_csv(ROOT/'research/16e/fairness.csv').fillna('').to_dict('records')}
@app.get('/api/health')
def health():  # no database query, so frequent platform health checks don't keep a free-tier database awake
    return {'status':'ok','model_version':MODEL_VERSION,'models_loaded':len(REGISTRY)}
@app.get('/api/research')
def research(): return RESEARCH
