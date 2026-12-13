import json
from .database import Base, engine, SessionLocal
from . import models

Base.metadata.create_all(bind=engine)
db = SessionLocal()
if not db.query(models.Course).first():
    courses = [
        ("វត្តិវិទ្យា ថ្នាក់ទី១២", "All"), ("English Level 2", "English"),
        ("English Conversation Basic", "English"), ("中文基础课程", "中文"),
        ("中文会话入门", "中文"), ("日本語の基礎", "日本語"), ("日本語会話入門", "日本語"),
    ]
    yt = ["4iqGSMFQfno", "bq6GBbh3uhU", "WFF1VbE-E3A"]
    for title, topic in courses:
        c = models.Course(title=title, topic=topic, views="90,500")
        db.add(c); db.flush()
        for i in range(1, 7):
            db.add(models.Lesson(course_id=c.id, number=i,
                                 title="How to Learn English To 2min",
                                 youtube_id=yt[(i - 1) % 3]))
if not db.query(models.QuizQuestion).first():
    banks = {
        "Math": [("What is 15 + 27?", ["32", "42", "52", "41"], 1),
                 ("What is 6 x 7?", ["36", "42", "48", "54"], 1)],
        "English": [("Which word is a verb?", ["Happy", "Quickly", "Run", "Table"], 2)],
        "Science": [("Which planet is closest to the Sun?", ["Venus", "Earth", "Mars", "Mercury"], 3)],
        "Khmer": [("What is the capital city of Cambodia?", ["Siem Reap", "Phnom Penh", "Battambang", "Kampot"], 1)],
    }
    for subject, qs in banks.items():
        for text, options, correct in qs:
            db.add(models.QuizQuestion(subject=subject, text=text,
                                       options=json.dumps(options), correct_index=correct))
if not db.query(models.Notification).first():
    db.add(models.Notification(icon="book.closed.fill", title="New lesson available",
                               message="English Level 2 — Lesson 07 is now open."))
    db.add(models.Notification(icon="checkmark.seal.fill", title="Homework complete",
                               message="Great job! Your certificate is ready to apply."))
db.commit()
print("Seeded SalaDigital database")
