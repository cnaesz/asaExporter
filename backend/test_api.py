#!/usr/bin/env python
"""
API Integration Test
Tests all endpoints with real data
"""

import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def test_api():
    """Test all API endpoints"""
    
    print("\n" + "="*70)
    print("API INTEGRATION TEST")
    print("="*70)
    
    # Test 1: Health Check
    print("\n1️⃣  HEALTH CHECK")
    print("-" * 70)
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    except Exception as e:
        print(f"✗ Error: {e}")
        return
    
    # Test 2: Get Current User (Admin)
    print("\n2️⃣  GET CURRENT USER (Admin)")
    print("-" * 70)
    headers = {"X-User-ID": "1"}
    response = requests.get(f"{BASE_URL}/api/users/me", headers=headers)
    print(f"Status: {response.status_code}")
    user = response.json()
    print(f"Username: {user['username']}")
    print(f"Role: {user['role']}")
    
    # Test 3: List All Users (Admin only)
    print("\n3️⃣  LIST ALL USERS (Admin)")
    print("-" * 70)
    response = requests.get(f"{BASE_URL}/api/users", headers=headers)
    print(f"Status: {response.status_code}")
    users = response.json()
    print(f"Total Users: {len(users)}")
    for u in users:
        print(f"  - {u['username']} ({u['role']})")
    
    # Test 4: List Tickets (Admin - sees all)
    print("\n4️⃣  LIST TICKETS (Admin - sees all)")
    print("-" * 70)
    response = requests.get(f"{BASE_URL}/api/tickets", headers=headers)
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Total Tickets: {data['total']}")
    for ticket in data['data'][:3]:  # Show first 3
        print(f"  - [{ticket['id']}] {ticket['title']} (Location: {ticket['location']})")
    
    # Test 5: Get Ticket Detail (Admin)
    print("\n5️⃣  GET TICKET DETAIL (Admin)")
    print("-" * 70)
    response = requests.get(f"{BASE_URL}/api/tickets/1", headers=headers)
    print(f"Status: {response.status_code}")
    ticket_data = response.json()
    ticket = ticket_data['ticket']
    print(f"ID: {ticket['id']}")
    print(f"Title: {ticket['title']}")
    print(f"ASA ID: {ticket['asa_id']}")
    print(f"Location: {ticket['location']}")
    print(f"Status: {ticket['status']}")
    print(f"Comments: {len(ticket_data['comments'])}")
    
    # Test 6: List Tickets (Specialist - sees only their building)
    print("\n6️⃣  LIST TICKETS (Specialist - سهند building)")
    print("-" * 70)
    headers_specialist = {"X-User-ID": "2"}  # specialist_sohend
    response = requests.get(f"{BASE_URL}/api/tickets", headers=headers_specialist)
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Tickets for Specialist: {data['total']}")
    for ticket in data['data']:
        print(f"  - [{ticket['id']}] {ticket['title']} (Location: {ticket['location']})")
    
    # Test 7: Try to access another building's ticket (should fail)
    print("\n7️⃣  TRY TO ACCESS ANOTHER BUILDING (Should fail)")
    print("-" * 70)
    response = requests.get(f"{BASE_URL}/api/tickets/3", headers=headers_specialist)  # ساعی ticket
    print(f"Status: {response.status_code}")
    if response.status_code != 200:
        print(f"✓ Correctly denied access")
        print(f"Message: {response.json()['detail']}")
    
    # Test 8: Add Comment (Specialist)
    print("\n8️⃣  ADD COMMENT (Specialist)")
    print("-" * 70)
    comment_text = "کارتریج دریافت شد و نصب شد"
    response = requests.post(
        f"{BASE_URL}/api/tickets/1/comments",
        headers=headers_specialist,
        json={"comment_text": comment_text}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"✓ Comment added")
        print(f"Comment ID: {result['comment']['id']}")
        print(f"Text: {result['comment']['text']}")
    
    # Test 9: Update Ticket Status (Admin only)
    print("\n9️⃣  UPDATE TICKET STATUS (Admin)")
    print("-" * 70)
    response = requests.patch(
        f"{BASE_URL}/api/tickets/1/status",
        headers=headers,
        json={"new_status": "TicketStatus.COMPLETED"}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"✓ Status updated")
        print(f"New Status: {result['ticket']['status']}")
        print(f"Message: {result['message']}")
    
    # Test 10: Try to update status (Specialist - should fail)
    print("\n🔟 TRY TO UPDATE STATUS (Specialist - should fail)")
    print("-" * 70)
    response = requests.patch(
        f"{BASE_URL}/api/tickets/2/status",
        headers=headers_specialist,
        json={"new_status": "TicketStatus.COMPLETED"}
    )
    print(f"Status: {response.status_code}")
    if response.status_code != 200:
        print(f"✓ Correctly denied access")
        print(f"Message: {response.json()['detail']}")
    
    # Test 11: Get Import Status (Admin)
    print("\n1️⃣1️⃣  GET IMPORT STATUS (Admin)")
    print("-" * 70)
    response = requests.get(f"{BASE_URL}/api/import/status", headers=headers)
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"Total Tickets: {result['total_tickets']}")
        print(f"By Status:")
        for status_item in result['by_status']:
            print(f"  - {status_item['status']}: {status_item['count']}")
    
    print("\n" + "="*70)
    print("✅ ALL TESTS COMPLETED!")
    print("="*70 + "\n")


if __name__ == "__main__":
    import time
    
    print("\n⏳ Waiting for server to be ready... (5 seconds)")
    time.sleep(5)
    
    try:
        test_api()
    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to server at http://localhost:8000")
        print("Make sure the FastAPI server is running:")
        print("  cd backend && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload")
    except Exception as e:
        print(f"✗ Test error: {e}")
        import traceback
        traceback.print_exc()
