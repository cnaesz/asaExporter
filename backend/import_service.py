"""
Import Service
Handles importing tickets from JSON files extracted from ASA system
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from sqlalchemy.orm import Session

from database import Ticket, TicketStatus
from schemas import TicketCreate


class TicketImporter:
    """
    Imports tickets from ASA JSON files
    
    ASA exports tickets as JSON with Persian field names and complex structure.
    This class extracts relevant fields and imports them into our database.
    """
    
    # Mapping ASA status codes to our internal statuses
    STATUS_MAPPING = {
        "1": TicketStatus.PENDING,        # در جریان
        "2": TicketStatus.PAUSED,         # متوقف شده
        "3": TicketStatus.COMPLETED,      # انجام شده
        "4": TicketStatus.RESOLVED,       # حل شده
        "5": TicketStatus.CLOSED,         # خاتمه یافته
    }
    
    @staticmethod
    def parse_json_file(file_path: str) -> Dict:
        """
        Parse a JSON file exported from ASA
        
        Args:
            file_path: Path to JSON file
            
        Returns:
            Dictionary with parsed ticket data
            
        Raises:
            ValueError: If file is invalid JSON or missing required fields
        """
        if not os.path.exists(file_path):
            raise ValueError(f"File not found: {file_path}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                raw_data = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON file: {e}")
        
        # Extract Properties (actual ticket data)
        if 'Properties' not in raw_data:
            raise ValueError("Invalid ASA format: missing 'Properties' field")
        
        props = raw_data['Properties']
        frags = raw_data.get('Frags', {})
        
        # Extract ticket fields
        ticket_data = {
            'asa_pk': raw_data.get('Pk'),
            'asa_id': props.get('Id', 'unknown'),
            'title': props.get('Description', 'No title'),
            'description': props.get('Description', ''),
            'case_category': frags.get('CaseCategory', ''),
            'location': frags.get('Contact.Location', '').split(';')[1] if ';' in frags.get('Contact.Location', '') else '',
            'organization': frags.get('Contact.Organization', '').split(';')[1] if ';' in frags.get('Contact.Organization', '') else '',
            'status': TicketImporter._map_status(props.get('CaseStatus', '1')),
            'opened_date': TicketImporter._parse_date(props.get('Times.OpenedDate', '')),
            'raw_data': raw_data  # Store original for reference
        }
        
        return ticket_data
    
    @staticmethod
    def _map_status(asa_status_code: str) -> TicketStatus:
        """
        Map ASA status code to internal status enum
        
        ASA uses numeric codes:
        1 = در جریان (Pending)
        2 = متوقف شده (Paused)
        3 = انجام شده (Completed)
        4 = حل شده (Resolved)
        5 = خاتمه یافته (Closed)
        """
        return TicketImporter.STATUS_MAPPING.get(str(asa_status_code), TicketStatus.PENDING)
    
    @staticmethod
    def _parse_date(date_str: str) -> Optional[datetime]:
        """
        Parse Persian/Gregorian date from ASA format
        
        ASA dates are in Persian calendar (1405/09/22 12:40:04 ب.ظ)
        For now, we extract the date but don't convert to Gregorian
        (you can enhance this later with proper Jalali to Gregorian conversion)
        """
        if not date_str:
            return None
        
        try:
            # Try parsing the format: "1405/09/22 12:40:04 ب.ظ"
            # Remove AM/PM indicator
            date_str = date_str.replace('ب.ظ', 'PM').replace('ق.ظ', 'AM')
            
            # For now, just store the string in description
            # TODO: Implement proper Jalali to Gregorian conversion
            return datetime.utcnow()
        except Exception:
            return None
    
    @staticmethod
    def import_from_file(
        db: Session, 
        file_path: str,
        skip_duplicates: bool = True
    ) -> Tuple[bool, str, Optional[Ticket]]:
        """
        Import a single ticket from JSON file
        
        Args:
            db: Database session
            file_path: Path to JSON file
            skip_duplicates: Skip if ticket with same ASA ID already exists
            
        Returns:
            Tuple of (success, message, ticket_or_none)
        """
        try:
            # Parse the JSON file
            ticket_data = TicketImporter.parse_json_file(file_path)
            
            # Check for duplicates
            if skip_duplicates:
                existing = db.query(Ticket).filter(
                    Ticket.asa_id == ticket_data['asa_id']
                ).first()
                
                if existing:
                    return False, f"Ticket {ticket_data['asa_id']} already exists", None
            
            # Create ticket object
            raw_data = ticket_data.pop('raw_data')
            opened_date = ticket_data.pop('opened_date')
            
            ticket = Ticket(
                **ticket_data,
                opened_date=opened_date
            )
            
            # Save to database
            db.add(ticket)
            db.commit()
            db.refresh(ticket)
            
            return True, f"Ticket {ticket_data['asa_id']} imported successfully", ticket
        
        except ValueError as e:
            return False, f"Invalid ticket file: {str(e)}", None
        except Exception as e:
            db.rollback()
            return False, f"Error importing ticket: {str(e)}", None
    
    @staticmethod
    def import_from_directory(
        db: Session,
        directory: str,
        skip_duplicates: bool = True,
        max_files: Optional[int] = None
    ) -> Dict:
        """
        Import all JSON files from a directory
        
        Args:
            db: Database session
            directory: Path to directory containing JSON files
            skip_duplicates: Skip if ticket already exists
            max_files: Limit number of files to import (for testing)
            
        Returns:
            Dictionary with import statistics
        """
        if not os.path.isdir(directory):
            return {
                'success': False,
                'message': f"Directory not found: {directory}",
                'imported': 0,
                'skipped': 0,
                'failed': 0,
                'errors': []
            }
        
        results = {
            'success': True,
            'message': '',
            'imported': 0,
            'skipped': 0,
            'failed': 0,
            'errors': [],
            'tickets': []
        }
        
        json_files = list(Path(directory).glob('*.json'))
        
        if max_files:
            json_files = json_files[:max_files]
        
        for json_file in json_files:
            success, message, ticket = TicketImporter.import_from_file(
                db,
                str(json_file),
                skip_duplicates=skip_duplicates
            )
            
            if success:
                results['imported'] += 1
                results['tickets'].append({
                    'id': ticket.id,
                    'asa_id': ticket.asa_id,
                    'title': ticket.title
                })
            elif 'already exists' in message:
                results['skipped'] += 1
            else:
                results['failed'] += 1
                results['errors'].append(message)
        
        results['message'] = (
            f"Import complete: {results['imported']} imported, "
            f"{results['skipped']} skipped, {results['failed']} failed"
        )
        
        return results


def import_tickets_batch(
    db: Session,
    file_paths: List[str],
    skip_duplicates: bool = True
) -> Dict:
    """
    Import multiple ticket files
    
    Args:
        db: Database session
        file_paths: List of file paths to import
        skip_duplicates: Skip if ticket already exists
        
    Returns:
        Import statistics
    """
    results = {
        'imported': 0,
        'skipped': 0,
        'failed': 0,
        'errors': []
    }
    
    for file_path in file_paths:
        success, message, _ = TicketImporter.import_from_file(
            db,
            file_path,
            skip_duplicates=skip_duplicates
        )
        
        if success:
            results['imported'] += 1
        elif 'already exists' in message:
            results['skipped'] += 1
        else:
            results['failed'] += 1
            results['errors'].append(message)
    
    return results
