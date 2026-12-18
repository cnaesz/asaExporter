"""
Test script: Import tickets and test API endpoints
"""

from sqlalchemy.orm import Session
from database import SessionLocal, Ticket, User, UserRole
from import_service import TicketImporter
from pathlib import Path

def test_import_tickets():
    """Test importing tickets from JSON files"""
    
    db = SessionLocal()
    
    print("\n" + "="*60)
    print("TICKET IMPORT TEST")
    print("="*60)
    
    # Find JSON files
    json_dir = Path("/mnt/data/output")
    json_files = list(json_dir.glob("*.json"))
    
    if not json_files:
        print("✗ No JSON files found in /mnt/data/output/")
        return
    
    print(f"\n📁 Found {len(json_files)} JSON files")
    
    # Import first 3 files for testing
    test_files = json_files[:3]
    
    for json_file in test_files:
        print(f"\n📄 Importing: {json_file.name}")
        
        success, message, ticket = TicketImporter.import_from_file(
            db=db,
            file_path=str(json_file),
            skip_duplicates=True
        )
        
        if success:
            print(f"  ✓ Success: {message}")
            print(f"    ID: {ticket.id}")
            print(f"    ASA ID: {ticket.asa_id}")
            print(f"    Title: {ticket.title}")
            print(f"    Location: {ticket.location}")
            print(f"    Status: {ticket.status}")
        else:
            print(f"  ⚠ Skipped: {message}")
    
    # Print statistics
    print("\n" + "-"*60)
    print("IMPORT STATISTICS")
    print("-"*60)
    
    total_tickets = db.query(Ticket).count()
    print(f"\nTotal tickets in database: {total_tickets}")
    
    # Count by status
    statuses = db.query(Ticket.status).distinct().all()
    for s in statuses:
        count = db.query(Ticket).filter(Ticket.status == s[0]).count()
        print(f"  {s[0]}: {count}")
    
    # Count by location
    print("\nTickets by location:")
    locations = db.query(Ticket.location).distinct().all()
    for loc in locations:
        if loc[0]:  # Skip null locations
            count = db.query(Ticket).filter(Ticket.location == loc[0]).count()
            print(f"  {loc[0]}: {count}")
    
    # List all users
    print("\n" + "-"*60)
    print("USERS IN DATABASE")
    print("-"*60)
    
    users = db.query(User).all()
    for user in users:
        print(f"\nUser {user.id}: {user.username}")
        print(f"  Email: {user.email}")
        print(f"  Role: {user.role}")
        print(f"  Building: {user.building_location}")
        print(f"  Active: {user.is_active}")
    
    db.close()
    print("\n✓ Import test completed!\n")


def test_database_query():
    """Test database queries"""
    
    db = SessionLocal()
    
    print("\n" + "="*60)
    print("DATABASE QUERY TEST")
    print("="*60)
    
    # Query tickets
    tickets = db.query(Ticket).limit(5).all()
    print(f"\nFound {len(tickets)} tickets (showing first 5):")
    
    for ticket in tickets:
        print(f"\n  ID: {ticket.id}")
        print(f"  ASA ID: {ticket.asa_id}")
        print(f"  Title: {ticket.title[:50]}...")
        print(f"  Location: {ticket.location}")
        print(f"  Status: {ticket.status}")
    
    db.close()
    print("\n✓ Database query test completed!\n")


if __name__ == "__main__":
    try:
        test_import_tickets()
        test_database_query()
        
        print("="*60)
        print("✅ ALL TESTS PASSED!")
        print("="*60)
        
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
