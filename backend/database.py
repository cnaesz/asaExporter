from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Enum, Boolean, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import enum

# Database Configuration
DATABASE_URL = "sqlite:///./ticket_manager.db"
# For PostgreSQL: DATABASE_URL = "postgresql://user:password@localhost/ticket_manager"

engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class TicketStatus(str, enum.Enum):
    """وضعیت‌های تیکت"""
    PENDING = "در_جریان"
    PAUSED = "متوقف_شده"
    COMPLETED = "انجام_شده"
    RESOLVED = "حل_شده"
    CLOSED = "خاتمه_یافته"


class UserRole(str, enum.Enum):
    """نقش‌های کاربری"""
    ADMIN = "ادمین"
    SPECIALIST = "کارشناس"
    VIEWER = "مشاهده‌کننده"


class User(Base):
    """مدل کاربر"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(255), unique=True, index=True)
    email = Column(String(255), unique=True, index=True)
    full_name = Column(String(255))
    phone = Column(String(20))
    hashed_password = Column(String(255))
    role = Column(Enum(UserRole), default=UserRole.SPECIALIST)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    building_location = Column(String(255), nullable=True)  # محل سکونت کارشناس
    
    # Relations
    tickets_assigned = relationship("Ticket", back_populates="assigned_to")
    comments = relationship("Comment", back_populates="author")
    logs = relationship("Log", back_populates="user")


class InventoryItem(Base):
    """مدل اقلام انبار"""
    __tablename__ = "inventory_items"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(100), unique=True, index=True)
    name = Column(String(255), index=True)
    category = Column(String(100))  # مثل: کارتریج، RAM، هارد، ویندوز
    unit_cost = Column(Float)  # هزینه واحد برای محاسبه سود
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relations
    ticket_items = relationship("TicketItem", back_populates="item")


class Ticket(Base):
    """مدل تیکت"""
    __tablename__ = "tickets"
    
    id = Column(Integer, primary_key=True, index=True)
    asa_pk = Column(Integer, unique=True, index=True)  # PK از ASA
    asa_id = Column(String(100), index=True)  # ID تیکت از ASA
    title = Column(String(255))
    description = Column(Text)
    status = Column(Enum(TicketStatus), default=TicketStatus.PENDING, index=True)
    
    # اطلاعات ASA
    case_category = Column(String(255), nullable=True)  # مثل: شارژ کارتریج
    location = Column(String(255), nullable=True)  # محل
    organization = Column(String(255), nullable=True)
    
    # اطلاعات مسئول
    assigned_to_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    assigned_at = Column(DateTime, nullable=True)
    
    # زمان‌ها
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    opened_date = Column(DateTime, nullable=True)
    completed_date = Column(DateTime, nullable=True)
    resolved_date = Column(DateTime, nullable=True)
    
    # پیگیری
    is_sms_sent = Column(Boolean, default=False)
    sms_verification_code = Column(String(10), nullable=True)
    sms_sent_at = Column(DateTime, nullable=True)
    
    # Relations
    assigned_to = relationship("User", back_populates="tickets_assigned")
    comments = relationship("Comment", back_populates="ticket", cascade="all, delete-orphan")
    items = relationship("TicketItem", back_populates="ticket", cascade="all, delete-orphan")
    logs = relationship("Log", back_populates="ticket", cascade="all, delete-orphan")


class TicketItem(Base):
    """مدل اقلام درخواستی یا تحویل داده شده در تیکت"""
    __tablename__ = "ticket_items"
    
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), index=True)
    item_id = Column(Integer, ForeignKey("inventory_items.id"), nullable=True)
    
    # اگر آیتم جدید باشد (غیر موجود در لیست)
    item_name = Column(String(255))
    item_category = Column(String(100), nullable=True)
    
    quantity = Column(Integer, default=1)
    unit_cost = Column(Float, nullable=True)  # هزینه واحد
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relations
    ticket = relationship("Ticket", back_populates="items")
    item = relationship("InventoryItem", back_populates="ticket_items")


class Comment(Base):
    """مدل نظرات و کامنت‌ها"""
    __tablename__ = "comments"
    
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), index=True)
    author_id = Column(Integer, ForeignKey("users.id"), index=True)
    
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relations
    ticket = relationship("Ticket", back_populates="comments")
    author = relationship("User", back_populates="comments")


class Log(Base):
    """لاگ کامل فعالیت‌های سیستم"""
    __tablename__ = "logs"
    
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    
    action = Column(String(255))  # مثل: "تیکت ایجاد شد"، "وضعیت تغیر یافت"، "کامنت افزوده شد"
    description = Column(Text, nullable=True)
    details = Column(Text, nullable=True)  # JSON برای جزئیات بیشتر
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relations
    ticket = relationship("Ticket", back_populates="logs")
    user = relationship("User", back_populates="logs")


class TicketStatus(Base):
    """تنظیمات وضعیت‌های تیکت (برای قابلیت تغییر آینده)"""
    __tablename__ = "ticket_statuses"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True)
    name_fa = Column(String(255))  # نام فارسی
    name_en = Column(String(255), nullable=True)
    color = Column(String(20), default="#999999")  # رنگ برای UI
    is_active = Column(Boolean, default=True)
    order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ایجاد تمام جداول
def init_db():
    Base.metadata.create_all(bind=engine)
