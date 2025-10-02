# 🏛️ Ethiopian Digital Identity - Government Services API

## Overview

This API provides endpoints for managing citizen government services including banks, penalties/fines, taxes, and court summons. All data is linked to users via their **National ID** (primary key).

**Base URL:** `/api/gov-services`

**Authentication:** Most GET endpoints require JWT authentication. POST endpoints for creating records don't require authentication (for government systems integration).

---

## 🏦 Banks API

### Create Bank Account

**Endpoint:** `POST /api/gov-services/banks`

**Description:** Register a bank account for a citizen

**Request Body:**
```json
{
  "national_id": "ETH-2025-12345678",
  "bank_name": "Commercial Bank of Ethiopia",
  "account_number": "1234567890",
  "account_type": "Savings",
  "branch": "Addis Ababa Main Branch",
  "balance": 10000.00,
  "status": "active"
}
```

**Required Fields:** `national_id`, `bank_name`, `account_number`

**Response (201):**
```json
{
  "success": true,
  "message": "Bank account created successfully",
  "bank_id": "67890abcdef12345"
}
```

---

### Get User Banks

**Endpoint:** `GET /api/gov-services/banks/<national_id>`

**Description:** Get all bank accounts for a citizen

**Headers:** `Authorization: Bearer <JWT_TOKEN>`

**Response (200):**
```json
{
  "success": true,
  "banks": [
    {
      "_id": "67890abcdef12345",
      "national_id": "ETH-2025-12345678",
      "user_id": "user123",
      "bank_name": "Commercial Bank of Ethiopia",
      "account_number": "1234567890",
      "account_type": "Savings",
      "branch": "Addis Ababa Main Branch",
      "balance": 10000.00,
      "status": "active",
      "created_at": "2025-10-02T10:30:00",
      "updated_at": "2025-10-02T10:30:00"
    }
  ]
}
```

---

## ⚖️ Penalties/Fines API

### Create Penalty

**Endpoint:** `POST /api/gov-services/penalties`

**Description:** Create a penalty or fine for a citizen

**Request Body:**
```json
{
  "national_id": "ETH-2025-12345678",
  "type": "Traffic Violation",
  "description": "Speeding - 20 km/h over limit",
  "amount": 500.00,
  "issued_by": "Traffic Police",
  "issued_date": "2025-10-02",
  "due_date": "2025-11-02",
  "location": "Addis Ababa, Bole Road"
}
```

**Required Fields:** `national_id`, `type`, `description`, `amount`

**Response (201):**
```json
{
  "success": true,
  "message": "Penalty created successfully",
  "penalty_id": "penalty123"
}
```

---

### Get User Penalties

**Endpoint:** `GET /api/gov-services/penalties/<national_id>`

**Description:** Get all penalties for a citizen

**Headers:** `Authorization: Bearer <JWT_TOKEN>`

**Response (200):**
```json
{
  "success": true,
  "penalties": [
    {
      "_id": "penalty123",
      "national_id": "ETH-2025-12345678",
      "type": "Traffic Violation",
      "description": "Speeding - 20 km/h over limit",
      "amount": 500.00,
      "issued_by": "Traffic Police",
      "issued_date": "2025-10-02",
      "due_date": "2025-11-02",
      "location": "Addis Ababa, Bole Road",
      "status": "pending",
      "paid_amount": 0.0,
      "payment_date": null
    }
  ]
}
```

---

### Settle Penalty

**Endpoint:** `POST /api/gov-services/penalties/<penalty_id>/settle`

**Description:** Pay or partially pay a penalty

**Headers:** `Authorization: Bearer <JWT_TOKEN>`

**Request Body:**
```json
{
  "amount": 500.00,
  "payment_method": "Bank Transfer",
  "reference_number": "REF123456"
}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Payment of 500.0 ETB processed successfully",
  "status": "paid",
  "remaining": 0
}
```

---

## 💰 Taxes API

### Create Tax Assessment

**Endpoint:** `POST /api/gov-services/taxes`

**Description:** Create a tax assessment for a citizen

**Request Body:**
```json
{
  "national_id": "ETH-2025-12345678",
  "tax_type": "Income Tax",
  "tax_year": "2025",
  "description": "Annual Income Tax Assessment",
  "amount": 15000.00,
  "due_date": "2025-12-31",
  "assessment_date": "2025-01-15"
}
```

**Required Fields:** `national_id`, `tax_type`, `amount`

**Response (201):**
```json
{
  "success": true,
  "message": "Tax assessment created successfully",
  "tax_id": "tax123"
}
```

---

### Get User Taxes

**Endpoint:** `GET /api/gov-services/taxes/<national_id>`

**Description:** Get all tax assessments for a citizen

**Headers:** `Authorization: Bearer <JWT_TOKEN>`

**Response (200):**
```json
{
  "success": true,
  "taxes": [
    {
      "_id": "tax123",
      "national_id": "ETH-2025-12345678",
      "tax_type": "Income Tax",
      "tax_year": "2025",
      "description": "Annual Income Tax Assessment",
      "amount": 15000.00,
      "due_date": "2025-12-31",
      "assessment_date": "2025-01-15",
      "status": "pending",
      "paid_amount": 0.0,
      "payment_date": null
    }
  ]
}
```

---

### Settle Tax

**Endpoint:** `POST /api/gov-services/taxes/<tax_id>/settle`

**Description:** Pay or partially pay a tax

**Headers:** `Authorization: Bearer <JWT_TOKEN>`

**Request Body:**
```json
{
  "amount": 15000.00,
  "payment_method": "Bank Transfer",
  "reference_number": "TAX-REF-123456"
}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Payment of 15000.0 ETB processed successfully",
  "status": "paid",
  "remaining": 0
}
```

---

## 📜 Court Summons API

### Create Summons

**Endpoint:** `POST /api/gov-services/summons`

**Description:** Create a court summons for a citizen

**Request Body:**
```json
{
  "national_id": "ETH-2025-12345678",
  "case_number": "CASE-2025-001",
  "court_name": "Addis Ababa High Court",
  "hearing_date": "2025-11-15",
  "hearing_time": "10:00 AM",
  "case_type": "Civil",
  "description": "Property Dispute",
  "location": "Court Room 3, Main Building",
  "issued_by": "Court Clerk"
}
```

**Required Fields:** `national_id`, `case_number`, `court_name`, `hearing_date`

**Response (201):**
```json
{
  "success": true,
  "message": "Summons created successfully",
  "summons_id": "summons123"
}
```

---

### Get User Summons

**Endpoint:** `GET /api/gov-services/summons/<national_id>`

**Description:** Get all court summons for a citizen

**Headers:** `Authorization: Bearer <JWT_TOKEN>`

**Response (200):**
```json
{
  "success": true,
  "summons": [
    {
      "_id": "summons123",
      "national_id": "ETH-2025-12345678",
      "case_number": "CASE-2025-001",
      "court_name": "Addis Ababa High Court",
      "hearing_date": "2025-11-15",
      "hearing_time": "10:00 AM",
      "case_type": "Civil",
      "description": "Property Dispute",
      "location": "Court Room 3, Main Building",
      "issued_by": "Court Clerk",
      "status": "pending",
      "acknowledged": false
    }
  ]
}
```

---

### Acknowledge Summons

**Endpoint:** `POST /api/gov-services/summons/<summons_id>/acknowledge`

**Description:** Citizen acknowledges receipt of summons

**Headers:** `Authorization: Bearer <JWT_TOKEN>`

**Response (200):**
```json
{
  "success": true,
  "message": "Summons acknowledged successfully"
}
```

---

## 📊 Example Usage

### Using cURL

**Create a Bank Account:**
```bash
curl -X POST http://localhost:5000/api/gov-services/banks \
  -H "Content-Type: application/json" \
  -d '{
    "national_id": "ETH-2025-12345678",
    "bank_name": "Commercial Bank of Ethiopia",
    "account_number": "1234567890",
    "account_type": "Savings",
    "balance": 10000.00
  }'
```

**Create a Penalty:**
```bash
curl -X POST http://localhost:5000/api/gov-services/penalties \
  -H "Content-Type: application/json" \
  -d '{
    "national_id": "ETH-2025-12345678",
    "type": "Traffic Violation",
    "description": "Speeding",
    "amount": 500.00
  }'
```

**Settle a Penalty:**
```bash
curl -X POST http://localhost:5000/api/gov-services/penalties/penalty123/settle \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{
    "amount": 500.00,
    "payment_method": "Bank Transfer"
  }'
```

---

### Using Python Requests

```python
import requests

BASE_URL = "http://localhost:5000/api/gov-services"

# Create penalty
penalty_data = {
    "national_id": "ETH-2025-12345678",
    "type": "Parking Violation",
    "description": "Parking in no-parking zone",
    "amount": 200.00,
    "issued_by": "City Traffic Authority"
}

response = requests.post(f"{BASE_URL}/penalties", json=penalty_data)
print(response.json())

# Get user penalties (requires JWT)
headers = {"Authorization": "Bearer YOUR_JWT_TOKEN"}
response = requests.get(f"{BASE_URL}/penalties/ETH-2025-12345678", headers=headers)
print(response.json())
```

---

## 🔒 Security Notes

- **POST endpoints** (create operations) don't require JWT - designed for government system integration
- **GET endpoints** require JWT authentication - protect user privacy
- **Settlement endpoints** require JWT - ensure only authorized users can pay
- All monetary values are in Ethiopian Birr (ETB)
- National ID is used as the primary key across all services
- MongoDB stores all records with automatic timestamps

---

## 📁 MongoDB Collections

The API creates these collections:

- `banks` - Bank account records
- `penalties` - Penalty/fine records
- `taxes` - Tax assessment records
- `summons` - Court summons records

All linked to users via `national_id` field.

---

## 🎯 Status Values

**Banks:** `active`, `inactive`, `closed`

**Penalties:** `pending`, `partial`, `paid`

**Taxes:** `pending`, `partial`, `paid`

**Summons:** `pending`, `acknowledged`, `completed`, `cancelled`

---

**🇪🇹 Ethiopian Digital Identity System - API v1.0** 