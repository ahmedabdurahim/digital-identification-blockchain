# Ethiopian Digital ID Portal - Aries/Indy Integration Setup

## 🇪🇹 Overview

This setup provides a complete Hyperledger Aries/Indy integration for the Ethiopian National Digital ID system, enabling real blockchain-based verifiable credentials.

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Indy Ledger    │    │ Issuer Agent    │    │ Holder Agent    │
│  (von-network)  │◄──►│ (Government)    │◄──►│ (Citizen)       │
│  Port: 9000     │    │ API: 8121       │    │ API: 8131       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 📋 Prerequisites

- **Docker & Docker Compose**
- **Python 3.11+**
- **Git**

## 🚀 Quick Start

### 1. Start the Indy Ledger

```bash
# Start local Indy ledger (von-network)
docker-compose up -d

# Verify ledger is running
curl http://localhost:9000/status
```

The ledger web interface will be available at: http://localhost:9000

### 2. Install Python Dependencies

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install Aries/Indy dependencies
pip install -r requirements.txt
```

### 3. Start the Issuer Agent (Government)

```bash
# Terminal 1 - Start issuer agent
python issuer_agent.py
```

Expected output:
```
🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹
ETHIOPIAN GOVERNMENT CREDENTIAL ISSUER AGENT
🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹

✅ Issuer Agent Running:
   🆔 DID: GvtDN3yYZaFENDCUNWGx7P
   📋 Schema: GvtDN3yYZaFENDCUNWGx7P:2:Ethiopian-Citizen-ID:1.0
   📜 Cred Def: GvtDN3yYZaFENDCUNWGx7P:3:CL:123:Ethiopian-Citizen-ID-Cred-Def
   🌐 API: http://localhost:8121
   🔧 Admin: http://localhost:8021

Ready to issue Ethiopian Digital ID credentials! 🎫
```

### 4. Start the Holder Agent (Citizen)

```bash
# Terminal 2 - Start holder agent
python holder_agent.py
```

Expected output:
```
🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹
ETHIOPIAN CITIZEN CREDENTIAL HOLDER AGENT
🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹🇪🇹

✅ Holder Agent Running:
   🆔 DID: HJkzThLpLnNmDpv93rQoBV
   📁 Wallet: holder_wallet
   🌐 API: http://localhost:8131
   🔧 Admin: http://localhost:8031

Ready to receive Ethiopian Digital ID credentials! 🎫

To connect with issuer:
  1. Get invitation from: http://localhost:8121/invite
  2. Post invitation to: http://localhost:8131/accept-invite
  3. View credentials at: http://localhost:8131/credentials
```

## 🧪 Testing the Complete Flow

### Step 1: Check Agent Status

```bash
# Check issuer status
curl http://localhost:8121/status

# Check holder status  
curl http://localhost:8131/status
```

### Step 2: Create Connection

```bash
# 1. Issuer creates invitation
curl -X POST http://localhost:8121/invite \
  -H "Content-Type: application/json"

# Response will include invitation JSON
```

```bash
# 2. Holder accepts invitation
curl -X POST http://localhost:8131/accept-invite \
  -H "Content-Type: application/json" \
  -d '{
    "invitation": {
      "@type": "https://didcomm.org/connections/1.0/invitation",
      "@id": "...",
      "label": "Ethiopian-Government-Issuer",
      "serviceEndpoint": "http://localhost:8020",
      "recipientKeys": ["..."]
    }
  }'
```

### Step 3: Issue Ethiopian Digital ID Credential

```bash
# Issue credential to connected citizen
curl -X POST http://localhost:8121/issue \
  -H "Content-Type: application/json" \
  -d '{
    "connection_id": "CONNECTION_ID_FROM_STEP_2",
    "citizen_data": {
      "first_name": "Abebe",
      "middle_name": "Kebede", 
      "last_name": "Tadesse",
      "national_id": "ET1234567890",
      "date_of_birth": "1990-05-15",
      "nationality": "Ethiopian",
      "email": "abebe.tadesse@example.com",
      "face_hash": "sha256_hash_of_face_embedding"
    }
  }'
```

### Step 4: Verify Credential Storage

```bash
# Check stored credentials on holder
curl http://localhost:8131/credentials

# Response:
{
  "status": "success",
  "credentials": [
    {
      "credential_id": "credential-uuid",
      "schema_id": "GvtDN3yYZaFENDCUNWGx7P:2:Ethiopian-Citizen-ID:1.0",
      "cred_def_id": "GvtDN3yYZaFENDCUNWGx7P:3:CL:123:Ethiopian-Citizen-ID-Cred-Def",
      "attributes": {
        "first_name": "Abebe",
        "middle_name": "Kebede",
        "last_name": "Tadesse",
        "national_id": "ET1234567890",
        "nationality": "Ethiopian",
        "issuer_did": "GvtDN3yYZaFENDCUNWGx7P"
      },
      "credential_type": "Ethiopian-Digital-ID"
    }
  ],
  "count": 1
}
```

### Step 5: Verify Identity

```bash
# Verify Ethiopian Digital ID
curl -X POST http://localhost:8131/verify-identity \
  -H "Content-Type: application/json"

# Response:
{
  "status": "success",
  "verified": true,
  "identity": {
    "full_name": "Abebe Kebede Tadesse",
    "national_id": "ET1234567890",
    "nationality": "Ethiopian",
    "issuer": "Ethiopian Government"
  }
}
```

## 🔗 API Reference

### Issuer Agent (Port 8121)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/status` | Agent status and configuration |
| POST | `/create-did` | Create public DID |
| POST | `/setup-schema` | Register schema and credential definition |
| POST | `/invite` | Create connection invitation |
| POST | `/issue` | Issue credential to holder |
| GET | `/connections` | List active connections |

### Holder Agent (Port 8131)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/status` | Agent status and stored credentials |
| POST | `/accept-invite` | Accept connection invitation |
| GET | `/credentials` | List all stored credentials |
| GET | `/credentials/{id}` | Get specific credential details |
| POST | `/present-proof` | Present credential proof |
| POST | `/verify-identity` | Verify Ethiopian Digital ID |
| GET | `/connections` | List active connections |

## 🏛️ Ledger Integration

### Genesis File

The agents automatically connect to the local von-network ledger using:
- **Genesis URL**: `http://localhost:9000/genesis`
- **Web Interface**: `http://localhost:9000`

### DIDs on Ledger

- **Issuer DID**: Government public DID registered as ENDORSER
- **Schema**: Ethiopian Citizen ID schema registered on ledger
- **Credential Definition**: CL signature credential definition

### Credential Attributes

The Ethiopian Digital ID credential includes:
- `first_name`, `middle_name`, `last_name`
- `national_id` (ET + 10 digits)
- `date_of_birth`, `nationality`
- `email`, `face_hash`
- `issued_date`, `issuer_did`

## 🔧 Configuration

### Issuer Agent Configuration

```python
agent_config = {
    'agent_name': 'Ethiopian-Government-Issuer',
    'admin_port': 8021,
    'inbound_port': 8020,
    'genesis_url': 'http://localhost:9000/genesis',
    'seed': '000000000000000000000000Issuer01',
    'wallet_name': 'issuer_wallet'
}
```

### Holder Agent Configuration

```python
agent_config = {
    'agent_name': 'Ethiopian-Citizen-Holder', 
    'admin_port': 8031,
    'inbound_port': 8030,
    'genesis_url': 'http://localhost:9000/genesis',
    'seed': '000000000000000000000000Holder01',
    'wallet_name': 'holder_wallet'
}
```

## 🛠️ Troubleshooting

### Common Issues

1. **Ledger not accessible**
   ```bash
   # Check if von-network is running
   docker-compose ps
   curl http://localhost:9000/status
   ```

2. **Agent fails to start**
   ```bash
   # Check port availability
   netstat -an | grep 8021  # Issuer admin port
   netstat -an | grep 8031  # Holder admin port
   ```

3. **Connection issues**
   ```bash
   # Check agent logs
   # Ensure both agents are on same ledger
   # Verify invitation format
   ```

4. **Credential issuance fails**
   ```bash
   # Ensure schema is set up: POST /setup-schema
   # Verify connection exists
   # Check credential data format
   ```

### Debug Mode

Enable debug logging:
```python
logging.basicConfig(level=logging.DEBUG)
```

## 🚀 Integration with Main Portal

### Flask App Integration

```python
# In your main Flask app
import requests

# Issue credential after citizen signup
def issue_digital_id_credential(citizen_data):
    response = requests.post('http://localhost:8121/issue', json={
        'connection_id': citizen_data['connection_id'],
        'citizen_data': citizen_data
    })
    return response.json()

# Verify citizen identity
def verify_citizen_identity(holder_api_url):
    response = requests.post(f'{holder_api_url}/verify-identity')
    return response.json()
```

### Citizen Portal Integration

```javascript
// Frontend: Connect citizen to government issuer
async function connectToGovernment() {
    // Get invitation from issuer
    const invitation = await fetch('http://localhost:8121/invite', {
        method: 'POST'
    });
    
    // Accept invitation on holder
    const connection = await fetch('http://localhost:8131/accept-invite', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ invitation: invitation.invitation })
    });
    
    return connection.connection_id;
}
```

## 📚 Further Reading

- [Hyperledger Aries Documentation](https://hyperledger-aries.readthedocs.io/)
- [Hyperledger Indy Documentation](https://hyperledger-indy.readthedocs.io/)
- [von-network GitHub](https://github.com/bcgov/von-network)
- [Aries Cloud Agent Python](https://github.com/hyperledger/aries-cloudagent-python)

## 🇪🇹 Ethiopian Digital ID Features

This implementation provides:
- ✅ **Blockchain-anchored credentials** on Indy ledger
- ✅ **Government issuer** with public DID
- ✅ **Citizen holders** with local wallets
- ✅ **Verifiable credentials** with cryptographic proofs
- ✅ **RESTful APIs** for integration
- ✅ **Ethiopian-specific** credential schema
- ✅ **Face hash** biometric binding
- ✅ **National ID** format compliance

Ready for production with proper endorser setup and production ledger! 🎉 