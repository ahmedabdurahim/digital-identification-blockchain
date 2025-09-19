"""
Government Interaction Models: Data structures for citizen-government interactions.

This module provides models for managing government services, bills, summons,
penalties, and tax records in the digital identity platform.
"""
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Dict, Any, Optional, List
from enum import Enum
from flask import current_app

from app.extensions import mongo


class BillType(Enum):
    """Types of government bills."""
    UTILITY = "utility"
    PROPERTY_TAX = "property_tax"
    BUSINESS_LICENSE = "business_license"
    VEHICLE_REGISTRATION = "vehicle_registration"
    HEALTH_PERMIT = "health_permit"
    EDUCATION_FEE = "education_fee"
    OTHER = "other"


class BillStatus(Enum):
    """Status of bills."""
    PENDING = "pending"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"


class SummonsType(Enum):
    """Types of summons."""
    COURT_APPEARANCE = "court_appearance"
    ADMINISTRATIVE_HEARING = "administrative_hearing"
    TRAFFIC_VIOLATION = "traffic_violation"
    TAX_INQUIRY = "tax_inquiry"
    BUSINESS_COMPLIANCE = "business_compliance"
    OTHER = "other"


class SummonsStatus(Enum):
    """Status of summons."""
    ISSUED = "issued"
    ACKNOWLEDGED = "acknowledged"
    ATTENDED = "attended"
    MISSED = "missed"
    RESOLVED = "resolved"


class PenaltyType(Enum):
    """Types of penalties."""
    TRAFFIC_FINE = "traffic_fine"
    TAX_PENALTY = "tax_penalty"
    LATE_PAYMENT = "late_payment"
    REGULATORY_VIOLATION = "regulatory_violation"
    ADMINISTRATIVE_FINE = "administrative_fine"
    OTHER = "other"


class PenaltyStatus(Enum):
    """Status of penalties."""
    ACTIVE = "active"
    PAID = "paid"
    APPEALED = "appealed"
    WAIVED = "waived"
    CANCELLED = "cancelled"


class TaxType(Enum):
    """Types of taxes."""
    INCOME_TAX = "income_tax"
    PROPERTY_TAX = "property_tax"
    BUSINESS_TAX = "business_tax"
    VEHICLE_TAX = "vehicle_tax"
    IMPORT_TAX = "import_tax"
    VAT = "vat"
    OTHER = "other"


@dataclass
class Bill:
    """
    Government bill record for citizen payments.
    
    Represents various types of government bills that citizens need to pay.
    """
    user_id: str  # MongoDB ObjectId of the citizen
    bill_id: str  # Unique bill identifier
    bill_type: str  # Type of bill (from BillType enum)
    amount: float  # Bill amount
    due_date: date  # Payment due date
    status: str = BillStatus.PENDING.value  # Bill status
    description: Optional[str] = None  # Bill description
    reference_number: Optional[str] = None  # Government reference number
    issued_by: Optional[str] = None  # Issuing authority
    issued_date: datetime = field(default_factory=datetime.utcnow)
    paid_date: Optional[datetime] = None  # Date when paid
    payment_method: Optional[str] = None  # How it was paid
    notes: Optional[str] = None  # Additional notes
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert bill to dictionary for MongoDB storage."""
        return {
            'user_id': self.user_id,
            'bill_id': self.bill_id,
            'bill_type': self.bill_type,
            'amount': self.amount,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'status': self.status,
            'description': self.description,
            'reference_number': self.reference_number,
            'issued_by': self.issued_by,
            'issued_date': self.issued_date,
            'paid_date': self.paid_date,
            'payment_method': self.payment_method,
            'notes': self.notes,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Bill':
        """Create Bill from dictionary."""
        # Handle date parsing
        due_date = data.get('due_date')
        if due_date and isinstance(due_date, str):
            try:
                due_date = datetime.fromisoformat(due_date).date()
            except ValueError:
                due_date = None
        
        return cls(
            user_id=data.get('user_id', ''),
            bill_id=data.get('bill_id', ''),
            bill_type=data.get('bill_type', BillType.OTHER.value),
            amount=data.get('amount', 0.0),
            due_date=due_date,
            status=data.get('status', BillStatus.PENDING.value),
            description=data.get('description'),
            reference_number=data.get('reference_number'),
            issued_by=data.get('issued_by'),
            issued_date=data.get('issued_date', datetime.utcnow()),
            paid_date=data.get('paid_date'),
            payment_method=data.get('payment_method'),
            notes=data.get('notes'),
            created_at=data.get('created_at', datetime.utcnow()),
            updated_at=data.get('updated_at', datetime.utcnow())
        )
    
    def is_overdue(self) -> bool:
        """Check if bill is overdue."""
        return (self.due_date and 
                datetime.now().date() > self.due_date and 
                self.status == BillStatus.PENDING.value)


@dataclass
class Summons:
    """
    Government summons record for citizen appearances.
    
    Represents legal or administrative summons requiring citizen response.
    """
    user_id: str  # MongoDB ObjectId of the citizen
    summons_id: str  # Unique summons identifier
    summons_type: str  # Type of summons (from SummonsType enum)
    reason: str  # Reason for summons
    date_issued: datetime  # When summons was issued
    appearance_date: datetime  # When citizen must appear
    location: str  # Where to appear
    status: str = SummonsStatus.ISSUED.value  # Summons status
    issuing_authority: Optional[str] = None  # Which authority issued it
    case_number: Optional[str] = None  # Associated case number
    instructions: Optional[str] = None  # Special instructions
    acknowledged_date: Optional[datetime] = None  # When citizen acknowledged
    resolution: Optional[str] = None  # How it was resolved
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert summons to dictionary for MongoDB storage."""
        return {
            'user_id': self.user_id,
            'summons_id': self.summons_id,
            'summons_type': self.summons_type,
            'reason': self.reason,
            'date_issued': self.date_issued,
            'appearance_date': self.appearance_date,
            'location': self.location,
            'status': self.status,
            'issuing_authority': self.issuing_authority,
            'case_number': self.case_number,
            'instructions': self.instructions,
            'acknowledged_date': self.acknowledged_date,
            'resolution': self.resolution,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Summons':
        """Create Summons from dictionary."""
        return cls(
            user_id=data.get('user_id', ''),
            summons_id=data.get('summons_id', ''),
            summons_type=data.get('summons_type', SummonsType.OTHER.value),
            reason=data.get('reason', ''),
            date_issued=data.get('date_issued', datetime.utcnow()),
            appearance_date=data.get('appearance_date', datetime.utcnow()),
            location=data.get('location', ''),
            status=data.get('status', SummonsStatus.ISSUED.value),
            issuing_authority=data.get('issuing_authority'),
            case_number=data.get('case_number'),
            instructions=data.get('instructions'),
            acknowledged_date=data.get('acknowledged_date'),
            resolution=data.get('resolution'),
            created_at=data.get('created_at', datetime.utcnow()),
            updated_at=data.get('updated_at', datetime.utcnow())
        )


@dataclass
class Penalty:
    """
    Government penalty record for citizen violations.
    
    Represents fines, penalties, and sanctions imposed by government.
    """
    user_id: str  # MongoDB ObjectId of the citizen
    penalty_id: str  # Unique penalty identifier
    penalty_type: str  # Type of penalty (from PenaltyType enum)
    description: str  # Description of the violation
    amount: float  # Penalty amount
    date_issued: datetime  # When penalty was issued
    status: str = PenaltyStatus.ACTIVE.value  # Penalty status
    violation_date: Optional[datetime] = None  # When violation occurred
    location: Optional[str] = None  # Where violation occurred
    issuing_officer: Optional[str] = None  # Officer who issued penalty
    issuing_authority: Optional[str] = None  # Authority that issued penalty
    case_number: Optional[str] = None  # Associated case number
    appeal_deadline: Optional[datetime] = None  # Deadline to appeal
    payment_deadline: Optional[datetime] = None  # Deadline to pay
    paid_date: Optional[datetime] = None  # When penalty was paid
    payment_method: Optional[str] = None  # How it was paid
    appeal_status: Optional[str] = None  # Appeal status if appealed
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert penalty to dictionary for MongoDB storage."""
        return {
            'user_id': self.user_id,
            'penalty_id': self.penalty_id,
            'penalty_type': self.penalty_type,
            'description': self.description,
            'amount': self.amount,
            'date_issued': self.date_issued,
            'status': self.status,
            'violation_date': self.violation_date,
            'location': self.location,
            'issuing_officer': self.issuing_officer,
            'issuing_authority': self.issuing_authority,
            'case_number': self.case_number,
            'appeal_deadline': self.appeal_deadline,
            'payment_deadline': self.payment_deadline,
            'paid_date': self.paid_date,
            'payment_method': self.payment_method,
            'appeal_status': self.appeal_status,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Penalty':
        """Create Penalty from dictionary."""
        return cls(
            user_id=data.get('user_id', ''),
            penalty_id=data.get('penalty_id', ''),
            penalty_type=data.get('penalty_type', PenaltyType.OTHER.value),
            description=data.get('description', ''),
            amount=data.get('amount', 0.0),
            date_issued=data.get('date_issued', datetime.utcnow()),
            status=data.get('status', PenaltyStatus.ACTIVE.value),
            violation_date=data.get('violation_date'),
            location=data.get('location'),
            issuing_officer=data.get('issuing_officer'),
            issuing_authority=data.get('issuing_authority'),
            case_number=data.get('case_number'),
            appeal_deadline=data.get('appeal_deadline'),
            payment_deadline=data.get('payment_deadline'),
            paid_date=data.get('paid_date'),
            payment_method=data.get('payment_method'),
            appeal_status=data.get('appeal_status'),
            created_at=data.get('created_at', datetime.utcnow()),
            updated_at=data.get('updated_at', datetime.utcnow())
        )


@dataclass
class Tax:
    """
    Government tax record for citizen tax obligations.
    
    Represents various types of taxes owed by citizens.
    """
    user_id: str  # MongoDB ObjectId of the citizen
    tax_id: str  # Unique tax identifier
    tax_type: str  # Type of tax (from TaxType enum)
    tax_year: int  # Tax year
    amount: float  # Tax amount owed
    due_date: date  # Payment due date
    paid: bool = False  # Whether tax has been paid
    description: Optional[str] = None  # Tax description
    assessment_date: Optional[datetime] = None  # When tax was assessed
    paid_date: Optional[datetime] = None  # When tax was paid
    payment_method: Optional[str] = None  # How it was paid
    penalties_applied: float = 0.0  # Additional penalties
    interest_applied: float = 0.0  # Interest charges
    refund_amount: float = 0.0  # Refund if overpaid
    filing_status: Optional[str] = None  # Filing status
    assessment_authority: Optional[str] = None  # Assessing authority
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert tax to dictionary for MongoDB storage."""
        return {
            'user_id': self.user_id,
            'tax_id': self.tax_id,
            'tax_type': self.tax_type,
            'tax_year': self.tax_year,
            'amount': self.amount,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'paid': self.paid,
            'description': self.description,
            'assessment_date': self.assessment_date,
            'paid_date': self.paid_date,
            'payment_method': self.payment_method,
            'penalties_applied': self.penalties_applied,
            'interest_applied': self.interest_applied,
            'refund_amount': self.refund_amount,
            'filing_status': self.filing_status,
            'assessment_authority': self.assessment_authority,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Tax':
        """Create Tax from dictionary."""
        # Handle date parsing
        due_date = data.get('due_date')
        if due_date and isinstance(due_date, str):
            try:
                due_date = datetime.fromisoformat(due_date).date()
            except ValueError:
                due_date = None
        
        return cls(
            user_id=data.get('user_id', ''),
            tax_id=data.get('tax_id', ''),
            tax_type=data.get('tax_type', TaxType.OTHER.value),
            tax_year=data.get('tax_year', datetime.now().year),
            amount=data.get('amount', 0.0),
            due_date=due_date,
            paid=data.get('paid', False),
            description=data.get('description'),
            assessment_date=data.get('assessment_date'),
            paid_date=data.get('paid_date'),
            payment_method=data.get('payment_method'),
            penalties_applied=data.get('penalties_applied', 0.0),
            interest_applied=data.get('interest_applied', 0.0),
            refund_amount=data.get('refund_amount', 0.0),
            filing_status=data.get('filing_status'),
            assessment_authority=data.get('assessment_authority'),
            created_at=data.get('created_at', datetime.utcnow()),
            updated_at=data.get('updated_at', datetime.utcnow())
        )
    
    def total_amount_due(self) -> float:
        """Calculate total amount due including penalties and interest."""
        return self.amount + self.penalties_applied + self.interest_applied


class GovernmentService:
    """
    Service class for government interaction operations in MongoDB.
    
    Provides methods for managing bills, summons, penalties, and taxes.
    """
    
    def __init__(self):
        """Initialize government service."""
        self.bills_collection = 'bills'
        self.summons_collection = 'summons'
        self.penalties_collection = 'penalties'
        self.taxes_collection = 'taxes'
    
    # Bill operations
    def create_bill(self, bill_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new bill for a citizen."""
        try:
            bill = Bill.from_dict(bill_data)
            result = mongo.db[self.bills_collection].insert_one(bill.to_dict())
            
            bill_dict = bill.to_dict()
            bill_dict['_id'] = str(result.inserted_id)
            
            current_app.logger.info(f"Created bill {bill.bill_id} for user {bill.user_id}")
            return bill_dict
            
        except Exception as e:
            current_app.logger.error(f"Failed to create bill: {str(e)}")
            raise ValueError(f"Bill creation failed: {str(e)}")
    
    def get_user_bills(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all bills for a user."""
        try:
            bills = list(mongo.db[self.bills_collection].find({'user_id': user_id}))
            for bill in bills:
                bill['_id'] = str(bill['_id'])
            return bills
        except Exception as e:
            current_app.logger.error(f"Failed to get bills for user {user_id}: {str(e)}")
            return []
    
    # Summons operations
    def create_summons(self, summons_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new summons for a citizen."""
        try:
            summons = Summons.from_dict(summons_data)
            result = mongo.db[self.summons_collection].insert_one(summons.to_dict())
            
            summons_dict = summons.to_dict()
            summons_dict['_id'] = str(result.inserted_id)
            
            current_app.logger.info(f"Created summons {summons.summons_id} for user {summons.user_id}")
            return summons_dict
            
        except Exception as e:
            current_app.logger.error(f"Failed to create summons: {str(e)}")
            raise ValueError(f"Summons creation failed: {str(e)}")
    
    def get_user_summons(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all summons for a user."""
        try:
            summons = list(mongo.db[self.summons_collection].find({'user_id': user_id}))
            for summon in summons:
                summon['_id'] = str(summon['_id'])
            return summons
        except Exception as e:
            current_app.logger.error(f"Failed to get summons for user {user_id}: {str(e)}")
            return []
    
    # Penalty operations
    def create_penalty(self, penalty_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new penalty for a citizen."""
        try:
            penalty = Penalty.from_dict(penalty_data)
            result = mongo.db[self.penalties_collection].insert_one(penalty.to_dict())
            
            penalty_dict = penalty.to_dict()
            penalty_dict['_id'] = str(result.inserted_id)
            
            current_app.logger.info(f"Created penalty {penalty.penalty_id} for user {penalty.user_id}")
            return penalty_dict
            
        except Exception as e:
            current_app.logger.error(f"Failed to create penalty: {str(e)}")
            raise ValueError(f"Penalty creation failed: {str(e)}")
    
    def get_user_penalties(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all penalties for a user."""
        try:
            penalties = list(mongo.db[self.penalties_collection].find({'user_id': user_id}))
            for penalty in penalties:
                penalty['_id'] = str(penalty['_id'])
            return penalties
        except Exception as e:
            current_app.logger.error(f"Failed to get penalties for user {user_id}: {str(e)}")
            return []
    
    # Tax operations
    def create_tax(self, tax_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new tax record for a citizen."""
        try:
            tax = Tax.from_dict(tax_data)
            result = mongo.db[self.taxes_collection].insert_one(tax.to_dict())
            
            tax_dict = tax.to_dict()
            tax_dict['_id'] = str(result.inserted_id)
            
            current_app.logger.info(f"Created tax {tax.tax_id} for user {tax.user_id}")
            return tax_dict
            
        except Exception as e:
            current_app.logger.error(f"Failed to create tax: {str(e)}")
            raise ValueError(f"Tax creation failed: {str(e)}")
    
    def get_user_taxes(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all taxes for a user."""
        try:
            taxes = list(mongo.db[self.taxes_collection].find({'user_id': user_id}))
            for tax in taxes:
                tax['_id'] = str(tax['_id'])
            return taxes
        except Exception as e:
            current_app.logger.error(f"Failed to get taxes for user {user_id}: {str(e)}")
            return []
    
    def get_government_stats(self) -> Dict[str, Any]:
        """Get statistics about government interactions."""
        try:
            stats = {
                'bills': {
                    'total': mongo.db[self.bills_collection].count_documents({}),
                    'pending': mongo.db[self.bills_collection].count_documents({'status': BillStatus.PENDING.value}),
                    'paid': mongo.db[self.bills_collection].count_documents({'status': BillStatus.PAID.value}),
                    'overdue': mongo.db[self.bills_collection].count_documents({'status': BillStatus.OVERDUE.value})
                },
                'summons': {
                    'total': mongo.db[self.summons_collection].count_documents({}),
                    'issued': mongo.db[self.summons_collection].count_documents({'status': SummonsStatus.ISSUED.value}),
                    'resolved': mongo.db[self.summons_collection].count_documents({'status': SummonsStatus.RESOLVED.value})
                },
                'penalties': {
                    'total': mongo.db[self.penalties_collection].count_documents({}),
                    'active': mongo.db[self.penalties_collection].count_documents({'status': PenaltyStatus.ACTIVE.value}),
                    'paid': mongo.db[self.penalties_collection].count_documents({'status': PenaltyStatus.PAID.value})
                },
                'taxes': {
                    'total': mongo.db[self.taxes_collection].count_documents({}),
                    'paid': mongo.db[self.taxes_collection].count_documents({'paid': True}),
                    'unpaid': mongo.db[self.taxes_collection].count_documents({'paid': False})
                }
            }
            return stats
        except Exception as e:
            current_app.logger.error(f"Failed to get government statistics: {str(e)}")
            return {'error': str(e)} 