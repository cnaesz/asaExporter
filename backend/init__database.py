# init_database.py
# Initialize database tables for Ticket Manager system

from database import engine, Base

def init_db():
    """Create all database tables"""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("✓ Database initialized successfully!")
    print(f"✓ Database file: ticket_manager.db")

if __name__ == "__main__":
    init_db()
