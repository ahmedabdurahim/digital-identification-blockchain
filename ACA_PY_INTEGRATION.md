# ACA-Py Integration Guide

## Overview

The Ethiopian Digital ID Portal now uses **clean HTTP API calls** to communicate with Aries Cloud Agent Python (ACA-Py) instead of direct Python module imports. This provides better service isolation and deployment flexibility.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Flask Application                           │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   Signup Route  │  │  Credential     │  │   Verification  │ │
│  │                 │  │  Management     │  │   Services      │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
│                              │                                  │
│  ┌─────────────────┐  ┌─────────────────┐                      │
│  │ aca_py_service  │  │  HTTP Requests  │                      │
│  │    .py          │  │  (No Direct     │                      │
│  │                 │  │   Imports)      │                      │
│  └─────────────────┘  └─────────────────┘                      │
└─────────────────────────────────────────────────────────────────┘
                              │ HTTP API Calls
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ACA-Py Container                             │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   Admin API     │  │    Wallet       │  │   Indy Ledger   │ │
│  │  Port: 8030     │  │   Management    │  │   Connection    │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## Quick Start

### 1. Start All Services

```bash
# Start Indy ledger + ACA-Py + Flask
docker-compose up -d

# Verify ACA-Py is running
curl http://localhost:8030/status

# Start Flask application
python app.py
```

### 2. Test ACA-Py Integration

```python
# In Python/Flask code
from app.services.aca_py_service import get_aca_service

aca_service = get_aca_service()

# Check health
health = aca_service.health_check()
print(health)  # {'healthy': True, 'status': {...}}

# Create DID
did_result = aca_service.create_did(method="sov")
print(did_result)  # {'success': True, 'did': '...', 'verkey': '...'}
```

## Service Components

### 1. ACA-Py Service (`app/services/aca_py_service.py`)

**Main Class**: `ACAService`

**Key Methods**:
- `create_did(method, seed)` - Create new DIDs
- `issue_credential(connection_id, cred_def_id, attributes)` - Issue credentials
- `verify_presentation(presentation_exchange_id)` - Verify proofs
- `create_invitation(alias)` - Create connection invitations
- `health_check()` - Check ACA-Py status

**Configuration**:
```python
ACA_PY_ADMIN_URL = "http://localhost:8030"  # or http://aca-py:8030 in Docker
ACA_PY_ADMIN_API_KEY = None  # Optional API key
```

### 2. Docker Services

**ACA-Py Container** (`docker-compose.yml`):
```yaml
aca-py:
  image: bcgovimages/aries-cloudagent:py36-1.16-1_0.7.4
  ports:
    - "8020:8020"  # Inbound transport  
    - "8030:8030"  # Admin API
  environment:
    - ACAPY_WALLET_NAME=ethiopian_government_wallet
    - ACAPY_SEED=000000000000000000Ethiopian01
    - ACAPY_ADMIN_INSECURE_MODE=true
```

**Key Ports**:
- `8020` - Inbound transport for DIDComm messages
- `8030` - Admin API for HTTP management

## API Examples

### Create Government DID

```bash
curl -X POST http://localhost:8030/wallet/did/create \
  -H "Content-Type: application/json" \
  -d '{
    "method": "sov",
    "options": {
      "seed": "000000000000000000Ethiopian01"
    }
  }'
```

### Create Schema

```bash
curl -X POST http://localhost:8030/schemas \
  -H "Content-Type: application/json" \
  -d '{
    "schema_name": "Ethiopian-Digital-ID",
    "schema_version": "1.0", 
    "attributes": ["first_name", "last_name", "national_id"]
  }'
```

### Issue Credential

```bash
curl -X POST http://localhost:8030/issue-credential/send \
  -H "Content-Type: application/json" \
  -d '{
    "connection_id": "12345",
    "credential_definition_id": "WgWxqztrNooG92RXvxSTWv:3:CL:20:tag",
    "credential_preview": {
      "@type": "issue-credential/1.0/credential-preview",
      "attributes": [
        {"name": "first_name", "value": "Abebe"},
        {"name": "last_name", "value": "Tadesse"},
        {"name": "national_id", "value": "ET1234567890"}
      ]
    }
  }'
```

## Environment Configuration

### Development (Local)

```bash
# .env file
ACA_PY_ADMIN_URL=http://localhost:8030
ACA_PY_INBOUND_URL=http://localhost:8020
```

### Production (Docker)

```bash
# .env file  
ACA_PY_ADMIN_URL=http://aca-py:8030
ACA_PY_INBOUND_URL=http://aca-py:8020
ACA_PY_ADMIN_API_KEY=your-secure-api-key
```

## Flask Integration

### Updated Routes

**Before** (Direct Imports):
```python
from aries_cloudagent.wallet import Wallet
from indy import did, wallet

# Direct SDK calls
wallet_handle = await wallet.open_wallet(config, creds)
did_result = await did.create_and_store_my_did(wallet_handle, "{}")
```

**After** (HTTP API):
```python
from app.services.aca_py_service import get_aca_service

# Clean HTTP API calls
aca_service = get_aca_service()
did_result = aca_service.create_did(method="sov")
```

### Error Handling

```python
try:
    did_result = aca_service.create_did()
    if did_result['success']:
        # Use did_result['did'] and did_result['verkey']
        pass
    else:
        # Handle error: did_result['error']
        pass
except ACAConnectionError:
    # ACA-Py service not available
    pass
except ACAOperationError:
    # ACA-Py operation failed
    pass
```

## Troubleshooting

### 1. ACA-Py Not Starting

```bash
# Check Docker logs
docker-compose logs aca-py

# Check if ports are available
netstat -an | grep 8030

# Restart services
docker-compose restart aca-py
```

### 2. Connection Refused

```bash
# Verify ACA-Py admin API
curl http://localhost:8030/status

# Check environment variables
echo $ACA_PY_ADMIN_URL

# Test from Flask
python -c "
from app.services.aca_py_service import get_aca_service
service = get_aca_service()
print(service.health_check())
"
```

### 3. Credential Issuance Fails

```bash
# Check if schema exists
curl http://localhost:8030/schemas/created

# Check if credential definition exists  
curl http://localhost:8030/credential-definitions/created

# Verify public DID
curl http://localhost:8030/wallet/did/public
```

## Benefits of HTTP API Approach

### ✅ **Service Isolation**
- Flask app and ACA-Py run in separate containers
- No Python dependency conflicts
- Independent scaling and updates

### ✅ **Deployment Flexibility**  
- ACA-Py can run on different servers
- Easy to switch between test/prod environments
- Cloud-native architecture

### ✅ **Maintainability**
- Clean separation of concerns
- Standard HTTP debugging tools
- Language-agnostic integration

### ✅ **Production Ready**
- Standard REST API patterns
- Built-in error handling
- Monitoring and logging support

## Next Steps

1. **Connection Management**: Implement proper DIDComm connections
2. **Proof Requests**: Add presentation request workflows  
3. **Revocation**: Implement credential revocation
4. **Monitoring**: Add ACA-Py health checks and metrics
5. **Security**: Enable API key authentication for production

---

**🇪🇹 Ready for Ethiopian National Deployment!**

The system now uses industry-standard HTTP APIs for all blockchain operations, providing a robust, scalable, and maintainable architecture for the Ethiopian Digital ID Portal. 