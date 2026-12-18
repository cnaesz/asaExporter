"""
FastAPI application - Ticket Management System
Simplified version without authentication
"""

from fastapi import FastAPI, Depends, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime
import json

from config import settings
from database import init_db, get_db, SessionLocal
from schemas import UserResponse, TicketResponse, UserCreate

# Initialize FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="Ticket Management System for ASA tickets",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
@app.on_event("startup")
async def startup():
    """Initialize database on startup"""
    init_db()
    print("✓ Database initialized")


# ============ Dependency: Get current user ============

async def get_current_user(
    x_user_id: int = Header(..., alias="X-User-ID", description="User ID from header"),
    db: Session = Depends(get_db)
):
    """
    Get current user from X-User-ID header
    
    Usage:
    - Frontend sends: X-User-ID: 1
    - Middleware validates user exists in database
    """
    from database import User
    
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-User-ID header is required"
        )
    
    user = db.query(User).filter(User.id == x_user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {x_user_id} not found"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is inactive"
        )
    
    return user


# ============ Health Check ============

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "ok",
        "app": settings.app_name,
        "timestamp": datetime.utcnow().isoformat()
    }


# ============ User Endpoints ============

@app.get("/api/users/me", response_model=UserResponse)
async def get_me(current_user = Depends(get_current_user)):
    """Get current user info"""
    return current_user


@app.get("/api/users/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get user by ID (admin only)"""
    from database import User, UserRole
    
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can view other users"
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return user


@app.get("/api/users", response_model=list[UserResponse])
async def list_users(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """List all users (admin only)"""
    from database import User, UserRole
    
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can list users"
        )
    
    users = db.query(User).all()
    return users


@app.post("/api/users", response_model=UserResponse)
async def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Create new user (admin only)"""
    from database import User, UserRole
    
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can create users"
        )
    
    # Check if username exists
    existing = db.query(User).filter(User.username == user_data.username).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists"
        )
    
    # Create new user
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        full_name=user_data.full_name,
        phone=user_data.phone,
        role=user_data.role,
        building_location=user_data.building_location
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return new_user


# ============ Ticket Endpoints ============

@app.get("/api/tickets")
async def list_tickets(
    skip: int = 0,
    limit: int = 50,
    status: str = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    List tickets with pagination and filtering
    - Admin: sees all tickets
    - Specialist: sees only tickets assigned to their building
    
    Query params:
    - skip: Pagination offset (default: 0)
    - limit: Pagination limit (default: 50)
    - status: Filter by ticket status (optional)
    """
    from database import Ticket, UserRole
    
    query = db.query(Ticket)
    
    # Role-based filtering
    if current_user.role == UserRole.ADMIN:
        pass  # Admin sees all
    else:
        # Specialist sees only their building's tickets
        query = query.filter(
            Ticket.location == current_user.building_location
        )
    
    # Status filtering
    if status:
        query = query.filter(Ticket.status == status)
    
    # Pagination
    total = query.count()
    tickets = query.offset(skip).limit(limit).all()
    
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "data": tickets
    }


@app.get("/api/tickets/{ticket_id}")
async def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Get ticket details with comments
    
    Specialists can only view tickets assigned to their building
    """
    from database import Ticket, UserRole, Comment
    
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    # Check access: specialists can only see their building's tickets
    if current_user.role != UserRole.ADMIN:
        if ticket.location != current_user.building_location:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only view tickets for your assigned building"
            )
    
    # Get comments
    comments = db.query(Comment).filter(
        Comment.ticket_id == ticket_id
    ).order_by(Comment.created_at.desc()).all()
    
    return {
        "ticket": ticket,
        "comments": comments
    }


@app.patch("/api/tickets/{ticket_id}/status")
async def update_ticket_status(
    ticket_id: int,
    new_status: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Update ticket status (admin only)
    
    Valid statuses: در جریان, متوقف شده, انجام شده, حل شده, خاتمه یافته
    """
    from database import Ticket, UserRole
    
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can change ticket status"
        )
    
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    old_status = ticket.status
    ticket.status = new_status
    ticket.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(ticket)
    
    # Log the change
    from crud import log_activity
    log_activity(
        db=db,
        user_id=current_user.id,
        action="status_change",
        entity_type="ticket",
        entity_id=ticket_id,
        details=f"Status changed from {old_status} to {new_status}"
    )
    
    return {
        "success": True,
        "ticket": ticket,
        "message": f"Status updated from {old_status} to {new_status}"
    }


@app.post("/api/tickets/{ticket_id}/comments")
async def add_comment(
    ticket_id: int,
    comment_text: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Add comment to ticket
    
    Specialists can comment on their building's tickets
    Admin can comment on any ticket
    """
    from database import Ticket, Comment, UserRole
    
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    # Check access
    if current_user.role != UserRole.ADMIN:
        if ticket.location != current_user.building_location:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only comment on tickets for your assigned building"
            )
    
    # Create comment
    comment = Comment(
        ticket_id=ticket_id,
        user_id=current_user.id,
        text=comment_text,
        created_at=datetime.utcnow()
    )
    
    db.add(comment)
    db.commit()
    db.refresh(comment)
    
    # Log the activity
    from crud import log_activity
    log_activity(
        db=db,
        user_id=current_user.id,
        action="comment_added",
        entity_type="ticket",
        entity_id=ticket_id,
        details=comment_text[:100]
    )
    
    return {
        "success": True,
        "comment": comment,
        "message": "Comment added successfully"
    }


# ============ Import Endpoints ============

@app.post("/api/import/tickets/directory")
async def import_tickets_from_directory(
    directory: str,
    max_files: int = None,
    skip_duplicates: bool = True,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Import tickets from JSON files in a directory
    
    Admin only. Scans directory for *.json files and imports them.
    
    Query params:
    - directory: Path to directory containing JSON files
    - max_files: Limit number of files to import (optional, for testing)
    - skip_duplicates: Skip if ticket already exists (default: true)
    """
    from database import UserRole
    from import_service import TicketImporter
    
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can import tickets"
        )
    
    result = TicketImporter.import_from_directory(
        db=db,
        directory=directory,
        skip_duplicates=skip_duplicates,
        max_files=max_files
    )
    
    # Log the import
    from crud import log_activity
    log_activity(
        db=db,
        user_id=current_user.id,
        action="bulk_import",
        entity_type="tickets",
        entity_id=0,
        details=f"Imported {result['imported']} tickets from {directory}"
    )
    
    return result


@app.post("/api/import/tickets/file")
async def import_single_ticket(
    file_path: str,
    skip_duplicates: bool = True,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Import a single ticket from JSON file
    
    Admin only.
    
    Query params:
    - file_path: Path to JSON file
    - skip_duplicates: Skip if ticket already exists (default: true)
    """
    from database import UserRole
    from import_service import TicketImporter
    
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can import tickets"
        )
    
    success, message, ticket = TicketImporter.import_from_file(
        db=db,
        file_path=file_path,
        skip_duplicates=skip_duplicates
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message
        )
    
    # Log the import
    from crud import log_activity
    log_activity(
        db=db,
        user_id=current_user.id,
        action="import",
        entity_type="ticket",
        entity_id=ticket.id,
        details=f"Imported ticket {ticket.asa_id}"
    )
    
    return {
        "success": True,
        "ticket": ticket,
        "message": message
    }


@app.get("/api/import/status")
async def get_import_status(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Get import statistics (admin only)
    
    Returns count of tickets by status
    """
    from database import Ticket, UserRole
    
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can view import status"
        )
    
    total = db.query(Ticket).count()
    
    # Count by status
    from sqlalchemy import func
    status_counts = db.query(
        Ticket.status,
        func.count(Ticket.id).label('count')
    ).group_by(Ticket.status).all()
    
    return {
        "total_tickets": total,
        "by_status": [
            {"status": s[0], "count": s[1]} for s in status_counts
        ]
    }


# ============ Error Handlers ============

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Global exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.utcnow().isoformat()
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
