# crud.py
"""
CRUD operations for database
Handles all database queries for tickets, users, inventory
"""

from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime
from typing import List, Optional

from database import (
    User, Ticket, TicketItem, InventoryItem, Comment, Log,
    UserRole, TicketStatus
)
from schemas import (
    UserCreate, UserUpdate, 
    TicketCreate, TicketUpdate,
    TicketItemCreate,
    CommentCreate,
    InventoryItemCreate
)


# ============ User CRUD ============

def get_user(db: Session, user_id: int) -> Optional[User]:
    """Get user by ID"""
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """Get user by username"""
    return db.query(User).filter(User.username == username).first()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Get user by email"""
    return db.query(User).filter(User.email == email).first()


def list_users(db: Session, skip: int = 0, limit: int = 100) -> List[User]:
    """List all users"""
    return db.query(User).offset(skip).limit(limit).all()


def list_specialists(db: Session, building_location: Optional[str] = None) -> List[User]:
    """List specialists, optionally filtered by building"""
    query = db.query(User).filter(User.role == UserRole.SPECIALIST)
    
    if building_location:
        query = query.filter(User.building_location == building_location)
    
    return query.all()


def create_user(db: Session, user_data: UserCreate) -> User:
    """Create new user"""
    db_user = User(
        username=user_data.username,
        email=user_data.email,
        full_name=user_data.full_name,
        phone=user_data.phone,
        role=user_data.role,
        building_location=user_data.building_location
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return db_user


def update_user(db: Session, user_id: int, user_data: UserUpdate) -> Optional[User]:
    """Update user"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return None
    
    update_data = user_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    
    db.commit()
    db.refresh(user)
    
    return user


def deactivate_user(db: Session, user_id: int) -> Optional[User]:
    """Deactivate user (soft delete)"""
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.is_active = False
        db.commit()
        db.refresh(user)
    
    return user


# ============ Inventory CRUD ============

def get_inventory_item(db: Session, item_id: int) -> Optional[InventoryItem]:
    """Get inventory item by ID"""
    return db.query(InventoryItem).filter(InventoryItem.id == item_id).first()


def get_inventory_by_code(db: Session, code: str) -> Optional[InventoryItem]:
    """Get inventory item by code"""
    return db.query(InventoryItem).filter(InventoryItem.code == code).first()


def list_inventory(db: Session, skip: int = 0, limit: int = 1000) -> List[InventoryItem]:
    """List all inventory items"""
    return db.query(InventoryItem).filter(
        InventoryItem.is_active == True
    ).offset(skip).limit(limit).all()


def create_inventory_item(db: Session, item_data: InventoryItemCreate) -> InventoryItem:
    """Create new inventory item"""
    db_item = InventoryItem(
        code=item_data.code,
        name=item_data.name,
        category=item_data.category,
        unit_cost=item_data.unit_cost,
        description=item_data.description
    )
    
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    
    return db_item


# ============ Ticket CRUD ============

def get_ticket(db: Session, ticket_id: int) -> Optional[Ticket]:
    """Get ticket by ID"""
    return db.query(Ticket).filter(Ticket.id == ticket_id).first()


def get_ticket_by_asa_id(db: Session, asa_id: str) -> Optional[Ticket]:
    """Get ticket by ASA ID"""
    return db.query(Ticket).filter(Ticket.asa_id == asa_id).first()


def list_tickets(db: Session, skip: int = 0, limit: int = 100) -> List[Ticket]:
    """List all tickets"""
    return db.query(Ticket).order_by(desc(Ticket.created_at)).offset(skip).limit(limit).all()


def list_tickets_by_specialist(
    db: Session, 
    specialist_id: int, 
    skip: int = 0, 
    limit: int = 100
) -> List[Ticket]:
    """List tickets assigned to specific specialist"""
    return db.query(Ticket).filter(
        Ticket.assigned_to_id == specialist_id
    ).order_by(desc(Ticket.created_at)).offset(skip).limit(limit).all()


def list_tickets_by_location(
    db: Session, 
    location: str,
    skip: int = 0,
    limit: int = 100
) -> List[Ticket]:
    """List tickets by location"""
    return db.query(Ticket).filter(
        Ticket.location == location
    ).order_by(desc(Ticket.created_at)).offset(skip).limit(limit).all()


def list_tickets_by_status(
    db: Session, 
    status: TicketStatus,
    skip: int = 0,
    limit: int = 100
) -> List[Ticket]:
    """List tickets by status"""
    return db.query(Ticket).filter(
        Ticket.status == status
    ).order_by(desc(Ticket.created_at)).offset(skip).limit(limit).all()


def create_ticket(db: Session, ticket_data: TicketCreate) -> Ticket:
    """Create new ticket from JSON import"""
    db_ticket = Ticket(
        asa_pk=ticket_data.asa_pk,
        asa_id=ticket_data.asa_id,
        title=ticket_data.title,
        description=ticket_data.description,
        status=ticket_data.status,
        case_category=ticket_data.case_category,
        location=ticket_data.location,
        organization=ticket_data.organization
    )
    
    db.add(db_ticket)
    db.commit()
    db.refresh(db_ticket)
    
    return db_ticket


def update_ticket(db: Session, ticket_id: int, ticket_data: TicketUpdate) -> Optional[Ticket]:
    """Update ticket"""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        return None
    
    # Update status
    if ticket_data.status and ticket_data.status != ticket.status:
        ticket.status = ticket_data.status
        
        # Set completion dates based on status
        if ticket_data.status == TicketStatus.COMPLETED:
            ticket.completed_date = datetime.utcnow()
        elif ticket_data.status == TicketStatus.RESOLVED:
            ticket.resolved_date = datetime.utcnow()
    
    # Update other fields
    update_data = ticket_data.dict(exclude_unset=True, exclude={"status"})
    for field, value in update_data.items():
        setattr(ticket, field, value)
    
    db.commit()
    db.refresh(ticket)
    
    return ticket


def assign_ticket(db: Session, ticket_id: int, specialist_id: int) -> Optional[Ticket]:
    """Assign ticket to specialist"""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        return None
    
    ticket.assigned_to_id = specialist_id
    ticket.assigned_at = datetime.utcnow()
    
    db.commit()
    db.refresh(ticket)
    
    return ticket


# ============ Ticket Items CRUD ============

def add_item_to_ticket(db: Session, ticket_id: int, item_data: TicketItemCreate) -> TicketItem:
    """Add item to ticket"""
    db_item = TicketItem(
        ticket_id=ticket_id,
        item_id=item_data.item_id,
        item_name=item_data.item_name,
        item_category=item_data.item_category,
        quantity=item_data.quantity,
        unit_cost=item_data.unit_cost
    )
    
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    
    return db_item


def list_ticket_items(db: Session, ticket_id: int) -> List[TicketItem]:
    """List all items in a ticket"""
    return db.query(TicketItem).filter(TicketItem.ticket_id == ticket_id).all()


# ============ Comments CRUD ============

def add_comment(db: Session, ticket_id: int, author_id: int, comment_data: CommentCreate) -> Comment:
    """Add comment to ticket"""
    db_comment = Comment(
        ticket_id=ticket_id,
        author_id=author_id,
        content=comment_data.content
    )
    
    db.add(db_comment)
    db.commit()
    db.refresh(db_comment)
    
    return db_comment


def get_ticket_comments(db: Session, ticket_id: int) -> List[Comment]:
    """Get all comments for a ticket"""
    return db.query(Comment).filter(
        Comment.ticket_id == ticket_id
    ).order_by(desc(Comment.created_at)).all()


# ============ Logs CRUD ============

def log_action(
    db: Session, 
    action: str, 
    description: Optional[str] = None,
    ticket_id: Optional[int] = None,
    user_id: Optional[int] = None
) -> Log:
    """Log an action"""
    db_log = Log(
        action=action,
        description=description,
        ticket_id=ticket_id,
        user_id=user_id
    )
    
    db.add(db_log)
    db.commit()
    
    return db_log


def get_ticket_logs(db: Session, ticket_id: int) -> List[Log]:
    """Get all logs for a ticket"""
    return db.query(Log).filter(
        Log.ticket_id == ticket_id
    ).order_by(desc(Log.created_at)).all()


# ============ Statistics ============

def get_specialist_stats(db: Session, specialist_id: int, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None):
    """Get statistics for a specialist"""
    query = db.query(Ticket).filter(Ticket.assigned_to_id == specialist_id)
    
    if start_date:
        query = query.filter(Ticket.created_at >= start_date)
    if end_date:
        query = query.filter(Ticket.created_at <= end_date)
    
    tickets = query.all()
    
    total_tickets = len(tickets)
    completed_tickets = len([t for t in tickets if t.status == TicketStatus.COMPLETED])
    resolved_tickets = len([t for t in tickets if t.status == TicketStatus.RESOLVED])
    
    # Calculate total revenue from items
    total_revenue = 0
    for ticket in tickets:
        for item in ticket.items:
            total_revenue += (item.quantity * (item.unit_cost or 0))
    
    return {
        "specialist_id": specialist_id,
        "total_tickets": total_tickets,
        "completed_tickets": completed_tickets,
        "resolved_tickets": resolved_tickets,
        "total_revenue": total_revenue
    }
