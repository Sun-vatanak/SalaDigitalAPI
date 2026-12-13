import json, os, random, shutil
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session
from jose import jwt
from passlib.context import CryptContext
from .database import Base, engine, get_db
from . import models

SECRET = os.getenv("JWT_SECRET", "saladigital-dev-secret-change-me")
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
Base.metadata.create_all(bind=engine)
os.makedirs("uploads", exist_ok=True)

app = FastAPI(title="SalaDigital API", version="1.0")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

class RegisterIn(BaseModel):
    name: str = ""; phone: str; password: str
    school_class: str = ""; school: str = ""; location: str = ""; language: str = "en"
class LoginIn(BaseModel):
    phone: str; password: str
class OtpIn(BaseModel):
    phone: str; code: str
class QuizSubmitIn(BaseModel):
    school_class: str; level: str; subject: str; answers: list[int]
class ChatIn(BaseModel):
    text: str = ""; kind: str = "text"

def token(user):
    return jwt.encode({"sub": str(user.id), "exp": datetime.now(timezone.utc) + timedelta(days=30)}, SECRET, algorithm="HS256")

def user_out(u):
    return {"id": u.id, "name": u.name, "phone": u.phone, "class": u.school_class,
            "school": u.school, "location": u.location, "language": u.language}

@app.get("/")
def root():
    return {"app": "SalaDigital API", "docs": "/docs"}

@app.post("/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if db.query(models.User).filter_by(phone=data.phone).first():
        raise HTTPException(400, "Phone already registered")
    code = f"{random.randint(0, 9999):04d}"
    u = models.User(name=data.name, phone=data.phone, password_hash=pwd.hash(data.password),
                    school_class=data.school_class, school=data.school, location=data.location,
                    language=data.language, otp_code=code)
    db.add(u); db.commit(); db.refresh(u)
    # TODO: send OTP by SMS. Dev mode returns the code.
    return {"user": user_out(u), "otp_dev_code": code}

@app.post("/verify-otp")
def verify_otp(data: OtpIn, db: Session = Depends(get_db)):
    u = db.query(models.User).filter_by(phone=data.phone).first()
    if not u or u.otp_code != data.code:
        raise HTTPException(400, "Wrong code")
    u.otp_code = None; db.commit()
    return {"token": token(u), "user": user_out(u)}

@app.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    u = db.query(models.User).filter_by(phone=data.phone).first()
    if not u or not pwd.verify(data.password, u.password_hash):
        raise HTTPException(401, "Wrong phone or password")
    return {"token": token(u), "user": user_out(u)}

@app.get("/courses")
def courses(topic: str = "All", db: Session = Depends(get_db)):
    q = db.query(models.Course)
    if topic != "All":
        q = q.filter_by(topic=topic)
    return [{"id": c.id, "title": c.title, "topic": c.topic, "channel": c.channel,
             "views": c.views, "image": c.image} for c in q.all()]

@app.get("/courses/{course_id}/lessons")
def lessons(course_id: int, db: Session = Depends(get_db)):
    rows = db.query(models.Lesson).filter_by(course_id=course_id).order_by(models.Lesson.number).all()
    return [{"id": l.id, "number": l.number, "title": l.title,
             "duration": l.duration, "youtube_id": l.youtube_id} for l in rows]

@app.get("/quiz")
def quiz(school_class: str = "Grade 12", level: str = "Beginner",
         subject: str = "Math", db: Session = Depends(get_db)):
    rows = (db.query(models.QuizQuestion)
            .filter_by(subject=subject).all())
    return [{"id": q.id, "text": q.text, "options": json.loads(q.options),
             "class": q.school_class, "level": q.level, "subject": q.subject} for q in rows]

@app.post("/quiz/submit")
def quiz_submit(data: QuizSubmitIn, db: Session = Depends(get_db)):
    rows = db.query(models.QuizQuestion).filter_by(subject=data.subject).all()
    score = sum(1 for q, a in zip(rows, data.answers) if q.correct_index == a)
    r = models.QuizResult(school_class=data.school_class, level=data.level,
                          subject=data.subject, score=score, total=len(rows))
    db.add(r); db.commit()
    return {"score": score, "total": len(rows)}

@app.post("/homework/upload")
def homework_upload(file: UploadFile = File(...), db: Session = Depends(get_db)):
    path = f"uploads/{datetime.now().timestamp():.0f}-{file.filename}"
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    h = models.Homework(file_name=file.filename, file_path=path)
    db.add(h); db.commit(); db.refresh(h)
    return {"id": h.id, "file_name": h.file_name, "url": "/" + path}

@app.get("/chat/messages")
def chat_list(db: Session = Depends(get_db)):
    rows = db.query(models.ChatMessage).order_by(models.ChatMessage.id).all()
    return [{"id": m.id, "kind": m.kind, "text": m.text,
             "file_path": m.file_path, "mine": m.mine} for m in rows]

@app.post("/chat/messages")
def chat_send(data: ChatIn, db: Session = Depends(get_db)):
    m = models.ChatMessage(kind=data.kind, text=data.text, mine=True)
    db.add(m); db.commit(); db.refresh(m)
    return {"id": m.id, "kind": m.kind, "text": m.text, "mine": m.mine}

@app.post("/chat/upload")
def chat_upload(kind: str = "photo", file: UploadFile = File(...), db: Session = Depends(get_db)):
    path = f"uploads/{datetime.now().timestamp():.0f}-{file.filename}"
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    m = models.ChatMessage(kind=kind, file_path=path, mine=True)
    db.add(m); db.commit(); db.refresh(m)
    return {"id": m.id, "kind": m.kind, "url": "/" + path}

@app.get("/notifications")
def notifications(db: Session = Depends(get_db)):
    rows = db.query(models.Notification).order_by(models.Notification.id.desc()).all()
    return [{"id": n.id, "icon": n.icon, "title": n.title,
             "message": n.message, "unread": n.unread} for n in rows]

@app.post("/notifications/{nid}/read")
def notification_read(nid: int, db: Session = Depends(get_db)):
    n = db.get(models.Notification, nid)
    if not n:
        raise HTTPException(404, "Not found")
    n.unread = False; db.commit()
    return {"ok": True}

# ---------- Admin dashboard ----------
from fastapi.responses import HTMLResponse

class CourseIn(BaseModel):
    title: str; topic: str = "All"; channel: str = "SalaDigital"; views: str = "0"; image: str = ""
class QuizIn(BaseModel):
    school_class: str = "Grade 12"; level: str = "Beginner"; subject: str = "Math"
    text: str; options: list[str]; correct_index: int = 0
class NotificationIn(BaseModel):
    icon: str = "bell.fill"; title: str; message: str

@app.get("/admin/stats")
def admin_stats(db: Session = Depends(get_db)):
    return {
        "users": db.query(models.User).count(),
        "courses": db.query(models.Course).count(),
        "lessons": db.query(models.Lesson).count(),
        "quiz_questions": db.query(models.QuizQuestion).count(),
        "quiz_results": db.query(models.QuizResult).count(),
        "homework": db.query(models.Homework).count(),
        "chat_messages": db.query(models.ChatMessage).count(),
        "notifications": db.query(models.Notification).count(),
    }

@app.get("/admin/users")
def admin_users(db: Session = Depends(get_db)):
    return [user_out(u) for u in db.query(models.User).all()]

@app.post("/admin/courses")
def admin_add_course(data: CourseIn, db: Session = Depends(get_db)):
    c = models.Course(**data.model_dump()); db.add(c); db.commit(); db.refresh(c)
    return {"id": c.id, "title": c.title, "topic": c.topic}

@app.delete("/admin/courses/{cid}")
def admin_delete_course(cid: int, db: Session = Depends(get_db)):
    c = db.get(models.Course, cid)
    if not c: raise HTTPException(404, "Not found")
    db.delete(c); db.commit(); return {"ok": True}

@app.post("/admin/quiz")
def admin_add_quiz(data: QuizIn, db: Session = Depends(get_db)):
    q = models.QuizQuestion(school_class=data.school_class, level=data.level,
                            subject=data.subject, text=data.text,
                            options=json.dumps(data.options), correct_index=data.correct_index)
    db.add(q); db.commit(); db.refresh(q); return {"id": q.id}

@app.delete("/admin/quiz/{qid}")
def admin_delete_quiz(qid: int, db: Session = Depends(get_db)):
    q = db.get(models.QuizQuestion, qid)
    if not q: raise HTTPException(404, "Not found")
    db.delete(q); db.commit(); return {"ok": True}

@app.post("/admin/notifications")
def admin_add_notification(data: NotificationIn, db: Session = Depends(get_db)):
    n = models.Notification(**data.model_dump()); db.add(n); db.commit(); db.refresh(n)
    return {"id": n.id, "title": n.title}

@app.get("/admin", response_class=HTMLResponse)
def admin_dashboard():
    return """<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SalaDigital Admin</title>
<style>
*{box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,sans-serif;background:#F4F5F5;margin:0;color:#111}
header{background:#fff;padding:14px 24px;display:flex;align-items:center;gap:12px;position:sticky;top:0;z-index:5;box-shadow:0 1px 8px rgba(0,0,0,.05)}
.logo{width:42px;height:42px;background:#00BCFF;border-radius:12px;color:#fff;display:grid;place-items:center;font-size:22px}
header b{font-size:20px}header span{color:#00BCFF}
main{max-width:1000px;margin:auto;padding:20px 16px 90px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px}
.card{background:#fff;border-radius:14px;padding:16px}
.card b{font-size:28px;color:#00BCFF;display:block}
section{background:#fff;border-radius:14px;padding:18px;margin-top:14px}
h2{font-size:18px;margin:0 0 12px}
input,select{padding:12px;border:0;background:#F4F5F5;border-radius:14px;margin:4px;font-size:15px;max-width:100%}
button{background:#00BCFF;color:#fff;border:0;padding:12px 18px;border-radius:14px;font-weight:600;cursor:pointer;font-size:15px}
table{width:100%;border-collapse:collapse;display:block;overflow-x:auto}
td,th{padding:9px 8px;border-bottom:1px solid #f0f0f0;text-align:left;white-space:nowrap}
.del{background:#ff3b30;padding:8px 12px}
nav{position:fixed;bottom:14px;left:50%;transform:translateX(-50%);background:rgba(255,255,255,.9);backdrop-filter:blur(14px);border-radius:28px;padding:10px 18px;display:flex;gap:22px;box-shadow:0 6px 24px rgba(0,0,0,.12);font-size:22px}
nav a{text-decoration:none}
@media(max-width:600px){header b{font-size:17px}.cards{grid-template-columns:1fr 1fr}input,select,button{width:100%;margin:4px 0}}
</style></head><body>
<header><div class="logo">📖</div><b>Sala<span>Digital</span> Admin</b>
<button style="margin-left:auto;background:#F4F5F5;color:#111" onclick="logout()">Logout</button></header>
<div id="login" style="max-width:380px;margin:60px auto;background:#fff;border-radius:16px;padding:28px">
<h2>Admin Login</h2>
<input id="au" placeholder="Username" style="width:90%"><br>
<input id="ap" type="password" placeholder="Password" style="width:90%"><br>
<button onclick="doLogin()" style="width:96%">Login</button>
<p id="lerr" style="color:red"></p>
<p style="color:#888;font-size:13px">Demo: admin / admin123</p></div>
<main id="dash" style="display:none">
<div class="cards" id="stats"></div>
<section><h2>Add Course</h2>
<input id="ct" placeholder="Course title">
<select id="ctopic"><option>All</option><option>English</option><option>中文</option><option>日本語</option></select>
<button onclick="addCourse()">Add Course</button>
<table id="courses"></table></section>
<section><h2>Add Quiz Question</h2>
<select id="qsubject"><option>Math</option><option>English</option><option>Science</option><option>Khmer</option></select>
<select id="qlevel"><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select>
<input id="qtext" placeholder="Question" size="40">
<input id="qoptions" placeholder="Options comma separated" size="40">
<input id="qcorrect" type="number" value="0" min="0" max="3" title="Correct index">
<button onclick="addQuiz()">Add Question</button></section>
<section><h2>Send Notification</h2>
<input id="ntitle" placeholder="Title"><input id="nmsg" placeholder="Message" size="40">
<button onclick="addNotif()">Send</button></section>
<section><h2>Users</h2><table id="users"></table></section>
</main>
<nav><a href="#" title="Home">🏠</a><a href="#courses" title="Courses">📚</a><a href="#users" title="Users">👤</a></nav>
<script>
async function load(){
 const s=await(await fetch('/admin/stats')).json();
 stats.innerHTML=Object.entries(s).map(([k,v])=>`<div class="card"><b>${v}</b>${k.replaceAll('_',' ')}</div>`).join('');
 const cs=await(await fetch('/courses')).json();
 courses.innerHTML='<tr><th>ID</th><th>Title</th><th>Topic</th><th></th></tr>'+cs.map(c=>`<tr><td>${c.id}</td><td>${c.title}</td><td>${c.topic}</td><td><button onclick="editCourse(${c.id},'${c.title.replaceAll("'","")}','${c.topic}')">Edit</button> <button class="del" onclick="delCourse(${c.id})">Delete</button></td></tr>`).join('');
 const us=await(await fetch('/admin/users')).json();
 users.innerHTML='<tr><th>ID</th><th>Name</th><th>Phone</th><th>Class</th><th>School</th><th>Control</th></tr>'+us.map(u=>`<tr><td>${u.id}</td><td>${u.name}</td><td>${u.phone}</td><td>${u.class}</td><td>${u.school}</td><td><button class="del" onclick="delUser(${u.id})">Delete</button></td></tr>`).join('');
}
async function addCourse(){await fetch('/admin/courses',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:ct.value,topic:ctopic.value})});load()}
async function delCourse(id){await fetch('/admin/courses/'+id,{method:'DELETE'});load()}
async function addQuiz(){await fetch('/admin/quiz',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subject:qsubject.value,level:qlevel.value,text:qtext.value,options:qoptions.value.split(',').map(x=>x.trim()),correct_index:+qcorrect.value})});alert('Question added');load()}
async function addNotif(){await fetch('/admin/notifications',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:ntitle.value,message:nmsg.value})});alert('Notification sent');load()}
async function doLogin(){
 const r=await fetch('/admin/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:au.value,password:ap.value})});
 if(!r.ok){lerr.textContent='Wrong username or password';return}
 localStorage.setItem('adminToken',(await r.json()).token);showDash();
}
function logout(){localStorage.removeItem('adminToken');location.reload()}
function showDash(){login.style.display='none';dash.style.display='block';load()}
async function delUser(id){if(confirm('Delete this user?')){await fetch('/admin/users/'+id,{method:'DELETE'});load()}}
async function editCourse(id,title,topic){
 const nt=prompt('Course title',title); if(!nt)return;
 const ntopic=prompt('Topic: All / English / 中文 / 日本語',topic)||topic;
 await fetch('/admin/courses/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:nt,topic:ntopic})});load();
}
if(localStorage.getItem('adminToken'))showDash();
</script></body></html>"""

# ---------- Admin login + user control ----------
class AdminLoginIn(BaseModel):
    username: str; password: str

@app.post("/admin/login")
def admin_login(data: AdminLoginIn):
    if data.username == os.getenv("ADMIN_USER", "admin") and \
       data.password == os.getenv("ADMIN_PASSWORD", "admin123"):
        return {"token": jwt.encode({"sub": "admin", "exp": datetime.now(timezone.utc) + timedelta(days=7)}, SECRET, algorithm="HS256")}
    raise HTTPException(401, "Wrong username or password")

@app.delete("/admin/users/{uid}")
def admin_delete_user(uid: int, db: Session = Depends(get_db)):
    u = db.get(models.User, uid)
    if not u: raise HTTPException(404, "Not found")
    db.delete(u); db.commit(); return {"ok": True}

@app.put("/admin/courses/{cid}")
def admin_update_course(cid: int, data: CourseIn, db: Session = Depends(get_db)):
    c = db.get(models.Course, cid)
    if not c: raise HTTPException(404, "Not found")
    c.title = data.title; c.topic = data.topic; c.channel = data.channel; c.views = data.views
    db.commit(); return {"id": c.id, "title": c.title, "topic": c.topic}
