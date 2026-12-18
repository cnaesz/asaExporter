# show_database.py
from database import SessionLocal
from database import User, InventoryItem, Ticket

def show_all_users():
    """Display all users"""
    db = SessionLocal()
    users = db.query(User).all()
    
    print("=" * 70)
    print("ALL USERS IN DATABASE")
    print("=" * 70)
    for user in users:
        print(f"ID: {user.id}")
        print(f"  Username: {user.username}")
        print(f"  Email: {user.email}")
        print(f"  Role: {user.role.value}")
        print(f"  Created: {user.created_at}")
        print("-" * 70)
    
    if not users:
        print("⚠️ No users found!")
    
    db.close()

if __name__ == "__main__":
    show_all_users()