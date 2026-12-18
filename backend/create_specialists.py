"""
Create specialist users for different building locations
"""

from database import SessionLocal, User, UserRole

def create_specialist_users():
    """Create test specialist users"""
    
    db = SessionLocal()
    
    print("\n" + "="*60)
    print("CREATING SPECIALIST USERS")
    print("="*60)
    
    specialists = [
        {
            "username": "specialist_sohend",
            "email": "sohend@company.local",
            "full_name": "علی احمدی",
            "phone": "09120000001",
            "building_location": "سهند"
        },
        {
            "username": "specialist_saei",
            "email": "saei@company.local",
            "full_name": "فاطمه رضوی",
            "phone": "09120000002",
            "building_location": "ساعی"
        },
        {
            "username": "viewer",
            "email": "viewer@company.local",
            "full_name": "محمد کریمی",
            "phone": "09120000003",
            "building_location": None
        }
    ]
    
    for spec in specialists:
        # Check if user exists
        existing = db.query(User).filter(User.username == spec["username"]).first()
        if existing:
            print(f"\n⚠ User '{spec['username']}' already exists")
            continue
        
        # Create user
        role = UserRole.VIEWER if spec["username"] == "viewer" else UserRole.SPECIALIST
        
        user = User(
            username=spec["username"],
            email=spec["email"],
            full_name=spec["full_name"],
            phone=spec["phone"],
            role=role,
            building_location=spec["building_location"],
            is_active=True
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        print(f"\n✓ Created user: {spec['username']}")
        print(f"  ID: {user.id}")
        print(f"  Email: {user.email}")
        print(f"  Role: {user.role}")
        print(f"  Building: {user.building_location}")
    
    # List all users
    print("\n" + "-"*60)
    print("ALL USERS")
    print("-"*60)
    
    users = db.query(User).all()
    for user in users:
        print(f"\nUser {user.id}: {user.username}")
        print(f"  Email: {user.email}")
        print(f"  Full Name: {user.full_name}")
        print(f"  Role: {user.role}")
        print(f"  Building: {user.building_location}")
    
    db.close()
    print("\n✓ User creation completed!\n")


if __name__ == "__main__":
    create_specialist_users()
