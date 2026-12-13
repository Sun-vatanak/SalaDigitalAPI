from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime
from sqlalchemy.sql import func
from .database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String, default="")
    phone = Column(String, unique=True, index=True)
    password_hash = Column(String)
    school_class = Column(String, default="")
    school = Column(String, default="")
    location = Column(String, default="")
    language = Column(String, default="en")
    otp_code = Column(String, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

class Course(Base):
    __tablename__ = "courses"
    id = Column(Integer, primary_key=True)
    title = Column(String)
    topic = Column(String, default="All")
    channel = Column(String, default="SalaDigital")
    views = Column(String, default="0")
    image = Column(String, default="")

class Lesson(Base):
    __tablename__ = "lessons"
    id = Column(Integer, primary_key=True)
    course_id = Column(ForeignKey("courses.id"))
    number = Column(Integer)
    title = Column(String)
    duration = Column(String, default="10:00 min")
    youtube_id = Column(String, default="")

class QuizQuestion(Base):
    __tablename__ = "quiz_questions"
    id = Column(Integer, primary_key=True)
    school_class = Column(String, default="Grade 12")
    level = Column(String, default="Beginner")
    subject = Column(String, default="Math")
    text = Column(String)
    options = Column(String)  # JSON list
    correct_index = Column(Integer)

class QuizResult(Base):
    __tablename__ = "quiz_results"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id"), nullable=True)
    school_class = Column(String); level = Column(String); subject = Column(String)
    score = Column(Integer); total = Column(Integer)
    created_at = Column(DateTime, server_default=func.now())

class Homework(Base):
    __tablename__ = "homework_submissions"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id"), nullable=True)
    file_name = Column(String); file_path = Column(String)
    created_at = Column(DateTime, server_default=func.now())

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id"), nullable=True)
    kind = Column(String, default="text")  # text/photo/video/voice/file
    text = Column(String, default="")
    file_path = Column(String, default="")
    mine = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id"), nullable=True)
    icon = Column(String, default="bell.fill")
    title = Column(String); message = Column(String)
    unread = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
