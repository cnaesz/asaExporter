# create_admin.py
# Create the first admin user for Ticket Manager system

from sqlalchemy.orm import Session
from database import SessionLocal, User, UserRole

def create_admin_user():
    """Create the first admin user"""
    db = SessionLocal()
    
    try:
        # Check if admin already exists
        existing_admin = db.query(User).filter(User.id == 1).first()
        if existing_admin:
            print("⚠️ Admin user already exists!")
            print(f"   ID: {existing_admin.id}")
            print(f"   Username: {existing_admin.username}")
            print(f"   Role: {existing_admin.role.value}")
            return
        
        # Create admin user
        admin = User(
            id=1,
            username="admin",
            email="admin@company.local",
            full_name="System Administrator",
            role=UserRole.ADMIN,
            is_active=True
        )
        
        db.add(admin)
        db.commit()
        db.refresh(admin)
        
        print("✓ Admin user created successfully!")
        print(f"   ID: {admin.id}")
        print(f"   Username: {admin.username}")
        print(f"   Email: {admin.email}")
        print(f"   Role: {admin.role.value}")
        print("")
        print("ℹ️ Use this in API requests:")
        print("   Header: X-User-ID: 1")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_admin_user()
