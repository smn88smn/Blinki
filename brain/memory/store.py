import sqlite3, json, time, re
from threading import RLock
from contextlib import contextmanager

STOP = {"و", "در", "به", "از", "که", "را", "با", "برای", "این", "آن", "یک", "من", "تو", "او", "ما", "شما", "است", "هست", "می", "شود", "های", "the", "a", "an", "is", "are", "to", "of", "and"}

def terms(text):
    return [x for x in re.findall(r"[\w\u0600-\u06ff]+", str(text).lower()) if len(x)>1 and x not in STOP]

class MemoryStore:
    """SQLite-backed persistent episodic, semantic and supervised-learning memory."""
    def __init__(self, path):
        self.path=str(path); self.lock=RLock()
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, content TEXT NOT NULL, metadata TEXT NOT NULL, created_at REAL NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS knowledge (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, content TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'unverified', created_at REAL NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS training_candidates (id INTEGER PRIMARY KEY AUTOINCREMENT, prompt TEXT NOT NULL, expected TEXT NOT NULL, source TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending_review', created_at REAL NOT NULL, reviewed_at REAL)")
            db.execute("CREATE TABLE IF NOT EXISTS feedback (id INTEGER PRIMARY KEY AUTOINCREMENT, event_id INTEGER, user_message TEXT NOT NULL, bad_answer TEXT NOT NULL, correction TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending_review', created_at REAL NOT NULL)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_events_kind_id ON events(kind,id DESC)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_knowledge_status ON knowledge(status,id DESC)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_candidates_status ON training_candidates(status,id DESC)")

    @contextmanager
    def _connect(self):
        db=sqlite3.connect(self.path,timeout=15)
        db.row_factory=sqlite3.Row
        db.execute("PRAGMA busy_timeout=15000")
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def add_event(self,kind,content,metadata=None):
        with self.lock,self._connect() as db:
            cur=db.execute("INSERT INTO events(kind,content,metadata,created_at) VALUES(?,?,?,?)",(kind,content,json.dumps(metadata or {},ensure_ascii=False),time.time()))
            return cur.lastrowid

    def add_knowledge(self,title,content,status="unverified"):
        with self.lock,self._connect() as db:
            cur=db.execute("INSERT INTO knowledge(title,content,status,created_at) VALUES(?,?,?,?)",(title,content,status,time.time())); return cur.lastrowid

    def set_knowledge_status(self,item_id,status):
        if status not in {"verified","rejected","needs_review","unverified"}: raise ValueError("invalid status")
        with self.lock,self._connect() as db:
            cur=db.execute("UPDATE knowledge SET status=? WHERE id=?",(status,int(item_id))); return cur.rowcount==1

    def add_candidate(self,prompt,expected,source="user"):
        with self.lock,self._connect() as db:
            cur=db.execute("INSERT INTO training_candidates(prompt,expected,source,status,created_at) VALUES(?,?,?,'pending_review',?)",(prompt,expected,source,time.time())); return cur.lastrowid

    def review_candidate(self,candidate_id,decision):
        if decision not in {"approved","rejected"}: raise ValueError("decision must be approved or rejected")
        with self.lock,self._connect() as db:
            cur=db.execute("UPDATE training_candidates SET status=?,reviewed_at=? WHERE id=? AND status='pending_review'",(decision,time.time(),int(candidate_id))); return cur.rowcount==1

    def add_feedback(self,user_message,bad_answer,correction,event_id=None):
        with self.lock,self._connect() as db:
            cur=db.execute("INSERT INTO feedback(event_id,user_message,bad_answer,correction,status,created_at) VALUES(?,?,?,?,'pending_review',?)",(event_id,user_message,bad_answer,correction,time.time())); return cur.lastrowid

    def review_feedback(self,feedback_id,decision):
        if decision not in {"approved","rejected"}: raise ValueError("invalid decision")
        with self.lock,self._connect() as db:
            cur=db.execute("UPDATE feedback SET status=? WHERE id=? AND status='pending_review'",(decision,int(feedback_id)))
            if cur.rowcount and decision=='approved':
                row=db.execute("SELECT user_message,correction FROM feedback WHERE id=?",(int(feedback_id),)).fetchone()
                db.execute("INSERT INTO training_candidates(prompt,expected,source,status,created_at,reviewed_at) VALUES(?,?,?,'approved',?,?)",(row['user_message'],row['correction'],'approved_feedback',time.time(),time.time()))
            return cur.rowcount==1

    def search(self,query,limit=10):
        q=set(terms(query))
        if not q: return []
        limit=max(1,min(int(limit),50)); results=[]
        with self.lock,self._connect() as db:
            rows=db.execute("SELECT id,kind,content,metadata,created_at FROM events ORDER BY id DESC LIMIT 600").fetchall()
            facts=db.execute("SELECT id,title,content,status,created_at FROM knowledge WHERE status IN ('verified','needs_review') ORDER BY id DESC LIMIT 400").fetchall()
            corrections=db.execute("SELECT id,user_message,correction,status,created_at FROM feedback WHERE status='approved' ORDER BY id DESC LIMIT 200").fetchall()
        for r in rows:
            t=set(terms(r['content'])); score=len(q&t)/max(1,len(q|t))
            if score>0: results.append((score,{'type':'event','id':r['id'],'kind':r['kind'],'content':r['content'],'metadata':json.loads(r['metadata'] or '{}'),'created_at':r['created_at']}))
        for r in facts:
            t=set(terms(r['title']+' '+r['content'])); score=1.35*len(q&t)/max(1,len(q|t))
            if score>0: results.append((score,{'type':'knowledge','id':r['id'],'title':r['title'],'content':r['content'],'status':r['status'],'created_at':r['created_at']}))
        for r in corrections:
            t=set(terms(r['user_message'])); score=1.5*len(q&t)/max(1,len(q|t))
            if score>0: results.append((score,{'type':'correction','id':r['id'],'prompt':r['user_message'],'answer':r['correction'],'created_at':r['created_at']}))
        results.sort(key=lambda x:(x[0],x[1].get('created_at',0)),reverse=True)
        return [dict(score=round(s,3),**item) for s,item in results[:limit]]

    def count(self,table,where="1=1",args=()):
        allowed={'events','knowledge','training_candidates','feedback'}
        if table not in allowed: raise ValueError('invalid table')
        with self._connect() as db: return db.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}",args).fetchone()[0]
    def count_events(self): return self.count('events')
    def count_knowledge(self): return self.count('knowledge')
    def counts(self): return {"events":self.count('events'),"knowledge":self.count('knowledge'),"verified_knowledge":self.count('knowledge',"status='verified'"),"pending_candidates":self.count('training_candidates',"status='pending_review'"),"approved_candidates":self.count('training_candidates',"status='approved'"),"pending_feedback":self.count('feedback',"status='pending_review'"),"approved_feedback":self.count('feedback',"status='approved'")}
    def list_knowledge(self,limit=30):
        with self._connect() as db: return [dict(r) for r in db.execute("SELECT * FROM knowledge ORDER BY id DESC LIMIT ?",(max(1,min(int(limit),100)),)).fetchall()]
    def list_candidates(self,status=None,limit=50):
        with self._connect() as db:
            if status: rows=db.execute("SELECT * FROM training_candidates WHERE status=? ORDER BY id DESC LIMIT ?",(status,max(1,min(int(limit),100)))).fetchall()
            else: rows=db.execute("SELECT * FROM training_candidates ORDER BY id DESC LIMIT ?",(max(1,min(int(limit),100)),)).fetchall()
            return [dict(r) for r in rows]
    def list_feedback(self,status=None,limit=50):
        with self._connect() as db:
            if status: rows=db.execute("SELECT * FROM feedback WHERE status=? ORDER BY id DESC LIMIT ?",(status,max(1,min(int(limit),100)))).fetchall()
            else: rows=db.execute("SELECT * FROM feedback ORDER BY id DESC LIMIT ?",(max(1,min(int(limit),100)),)).fetchall()
            return [dict(r) for r in rows]
