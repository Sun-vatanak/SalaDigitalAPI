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
