from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional, List
from enum import Enum


# ============ Enum Schemas ============

class TicketStatusEnum(str, Enum):
    PENDING = "در_جریان"
    PAUSED = "متوقف_شده"
    COMPLETED = "انجام_شده"
    RESOLVED = "حل_شده"
    CLOSED = "خاتمه_یافته"


class UserRoleEnum(str, Enum):
    ADMIN = "ادمین"
    SPECIALIST = "کارشناس"
    VIEWER = "مشاهده‌کننده"


# ============ User Schemas ============

class UserBase(BaseModel):
    username: str
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    role: UserRoleEnum = UserRoleEnum.SPECIALIST
    building_location: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    phone: Optional[str] = None
    building_location: Optional[str] = None


class UserResponse(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ============ InventoryItem Schemas ============

class InventoryItemBase(BaseModel):
    code: str
    name: str
    category: str
    unit_cost: float
    description: Optional[str] = None


class InventoryItemCreate(InventoryItemBase):
    pass


class InventoryItemUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    unit_cost: Optional[float] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class InventoryItemResponse(InventoryItemBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ============ TicketItem Schemas ============

class TicketItemBase(BaseModel):
    item_id: Optional[int] = None
    item_name: str
    item_category: Optional[str] = None
    quantity: int = 1
    unit_cost: Optional[float] = None


class TicketItemCreate(TicketItemBase):
    pass


class TicketItemResponse(TicketItemBase):
    id: int
    ticket_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ============ Comment Schemas ============

class CommentBase(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)


class CommentCreate(CommentBase):
    pass


class CommentResponse(CommentBase):
    id: int
    ticket_id: int
    author_id: int
    author: Optional[UserResponse] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============ Ticket Schemas ============

class TicketBase(BaseModel):
    title: str
    description: str
    status: TicketStatusEnum = TicketStatusEnum.PENDING
    case_category: Optional[str] = None
    location: Optional[str] = None
    organization: Optional[str] = None


class TicketCreate(TicketBase):
    asa_pk: int
    asa_id: str


class TicketUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TicketStatusEnum] = None
    assigned_to_id: Optional[int] = None
    case_category: Optional[str] = None
    location: Optional[str] = None


class TicketResponse(TicketBase):
    id: int
    asa_pk: int
    asa_id: str
    assigned_to_id: Optional[int] = None
    assigned_to: Optional[UserResponse] = None
    is_sms_sent: bool
    created_at: datetime
    opened_date: Optional[datetime] = None
    completed_date: Optional[datetime] = None
    resolved_date: Optional[datetime] = None
    items: List[TicketItemResponse] = []
    comments: List[CommentResponse] = []

    class Config:
        from_attributes = True


class TicketDetailResponse(TicketResponse):
    """تیکت با جزئیات کامل"""
    pass


# ============ Log Schemas ============

class LogResponse(BaseModel):
    id: int
    ticket_id: Optional[int] = None
    user_id: Optional[int] = None
    action: str
    description: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ============ Statistics Schemas ============

class SpecialistStats(BaseModel):
    specialist_id: int
    specialist_name: str
    total_tickets: int
    completed_tickets: int
    resolved_tickets: int
    total_revenue: float  # جمع هزینه‌های انجام شده
    items_delivered: dict  # تعداد هر نوع آیتم


class DateRangeStats(BaseModel):
    start_date: datetime
    end_date: datetime
    total_tickets: int
    completed_tickets: int
    resolved_tickets: int
    total_revenue: float
    by_specialist: List[SpecialistStats]
    by_category: dict


# ============ SMS Schemas ============

class SMSPayload(BaseModel):
    ticket_id: int
    phone_number: str
    items: List[str]  # لیست اقلام تحویل داده شده
    verification_code: str


class SMSVerifyRequest(BaseModel):
    ticket_id: int
    verification_code: str


# ============ Import Schemas ============

class TicketImportRequest(BaseModel):
    """درخواست import تیکت‌های JSON"""
    source: str  # "json_file" یا "api"
    data: dict  # داده‌های JSON از ASA


class BulkImportRequest(BaseModel):
    """درخواست import گروهی"""
    tickets: List[dict]  # لیست فایل‌های JSON


class ImportResponse(BaseModel):
    success: int
    failed: int
    errors: List[str]
