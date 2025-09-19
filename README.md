# 🇪🇹 Ethiopian National Digital ID Portal

**A comprehensive blockchain-powered digital identity platform combining biometric verification, face-based authentication, and verifiable credentials on Hyperledger Indy.**

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.3+-green.svg)](https://flask.palletsprojects.com)
[![MongoDB](https://img.shields.io/badge/MongoDB-Latest-green.svg)](https://mongodb.com)
[![Hyperledger Indy](https://img.shields.io/badge/Hyperledger-Indy-orange.svg)](https://hyperledger-indy.readthedocs.io)
[![Docker](https://img.shields.io/badge/Docker-Required-blue.svg)](https://docker.com)

## 🌟 Overview

The Ethiopian National Digital ID Portal is a modern, secure, and blockchain-integrated platform that provides:

- **🔐 Biometric Authentication**: Advanced face recognition with duplicate detection
- **🆔 National ID Generation**: Automatic Ethiopian format ID creation (ET + 10 digits)
- **🏛️ Blockchain Integration**: Real verifiable credentials on Hyperledger Indy
- **🌐 Government Services**: Integrated bill management, penalties, and citizen services
- **📱 Modern UI**: Responsive design with Ethiopian cultural branding

## ✨ Key Features

### 🔒 Advanced Security
- **Face-based duplicate prevention** using OpenCV and similarity matching
- **Multi-step signup process** with camera verification
- **JWT authentication** with role-based access control
- **Blockchain-anchored credentials** for tamper-proof verification

### 🏗️ Blockchain Integration
- **Automatic Docker/Indy ledger startup** - just run `python app.py`
- **Government issuer DID** with proper endorser role
- **Verifiable credentials** using W3C standards
- **Cryptographic signatures** for all issued credentials

### 👥 Multi-Role System
- **Citizens**: Face-based registration, credential management, service access
- **Government**: Credential issuance, citizen management, service delivery
- **Verifiers**: Credential verification and validation

### 🎨 User Experience
- **Ethiopian-themed design** with flag colors and cultural elements
- **Progressive signup flow** with real-time validation
- **Responsive dashboard** for all device types
- **Multi-language support** (English/Amharic elements)

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+** with pip
- **Docker & Docker Compose** (for blockchain ledger)
- **MongoDB** (local or cloud)
- **Git** for repository management

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/ahmedabdurahim/digital-identification-blockchain.git
cd digital-identification-blockchain

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment variables
cp .env.example .env
# Edit .env with your MongoDB URI and other settings
```

### Run the Complete System

```bash
# Just run the Flask app - blockchain starts automatically!
python app.py
```

**🎉 That's it!** The system will automatically:
- ✅ Start Docker containers for the Indy ledger
- ✅ Initialize blockchain client with government DID
- ✅ Connect to MongoDB
- ✅ Set up credential schema and definitions
- ✅ Launch the Flask application

### Verify System Status

```bash
# Check blockchain integration
flask ledger-status

# Access the application
# Main portal: http://localhost:5003
# Signup page: http://localhost:5003/signup/
# Dashboard: http://localhost:5003/dashboard/login-page
```

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Flask Application                           │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   Face-Based    │  │   Government    │  │   Blockchain    │ │
│  │    Signup       │  │   Services      │  │   Integration   │ │
│  │                 │  │                 │  │   (Indy)        │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                    │
                    ┌──────────────────────────┐
                    │   Automatic Startup      │
                    │   Docker Management      │
                    └──────────────────────────┘
                                    │
┌─────────────────────────────────────────────────────────────────┐
│                von-network (Hyperledger Indy)                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────┐ │
│  │   Node 1    │  │   Node 2    │  │   Node 3    │  │ Node 4  │ │
│  │ Port: 9701  │  │ Port: 9703  │  │ Port: 9705  │  │Port:9707│ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────┘ │
│                        Indy Ledger Network                      │
└─────────────────────────────────────────────────────────────────┘
```

## 📚 API Reference

### Authentication Endpoints

```bash
# Register new citizen (traditional)
POST /auth/register
{
  "email": "citizen@example.com",
  "password": "SecurePass123",
  "first_name": "Abebe",
  "last_name": "Tadesse"
}

# Face-based signup (blockchain-integrated)
POST /signup/
{
  "first_name": "Abebe",
  "last_name": "Tadesse",
  "email": "abebe@example.com",
  "password": "SecurePass123",
  "nationality": "Ethiopian",
  "date_of_birth": "1990-05-15",
  "photo": "data:image/jpeg;base64,..."
}

# Login
POST /auth/login
{
  "email": "user@example.com",
  "password": "password"
}
```

### Government Services

```bash
# Create bill for citizen
POST /gov/bill
{
  "user_id": "citizen_id",
  "type": "utility",
  "amount": 500.00,
  "due_date": "2024-02-15"
}

# Issue credential
POST /credentials/issue
{
  "user_id": "citizen_id",
  "type": "national_id",
  "data": {...}
}
```

### Blockchain Operations

```bash
# Check ledger status
GET /status

# Verify credential
POST /credentials/verify
{
  "credential_id": "eth-digital-id-123"
}
```

## 🗄️ Data Models

### User Profile (MongoDB)

```javascript
{
  "_id": ObjectId("..."),
  "email": "citizen@example.com",
  "password_hash": "bcrypt_hash",
  "role": "citizen",
  "profile": {
    "first_name": "Abebe",
    "middle_name": "Kebede",
    "last_name": "Tadesse",
    "national_id": "ET1234567890",
    "date_of_birth": "1990-05-15",
    "nationality": "Ethiopian",
    "face_embedding": [...],
    "face_hash": "sha256_hash",
    "signup_method": "face_verification"
  },
  "blockchain_credential": {
    "credential_id": "eth-digital-id-ET1234567890",
    "citizen_did": "HJkzThLpLnNmDpv93rQoBV",
    "schema_id": "GvtDN3yYZaFENDCUNWGx7P:2:Ethiopian-Digital-ID:1.0",
    "issued_at": "2024-01-15T10:30:00Z",
    "issuer": "Ethiopian Government"
  },
  "created_at": "2024-01-15T10:30:00Z"
}
```

### Blockchain Schema (Indy Ledger)

```
Schema: Ethiopian-Digital-ID v1.0
Attributes:
- first_name, middle_name, last_name
- national_id, date_of_birth, nationality
- email, face_hash, issued_date, issuer_did

Government Issuer DID: GvtDN3yYZaFENDCUNWGx7P
Credential Definition: CL (Camenisch-Lysyanskaya)
```

## 🛠️ Technical Implementation

### Core Technologies

- **Backend**: Flask 2.3+ with blueprints architecture
- **Database**: MongoDB with PyMongo
- **Blockchain**: Hyperledger Indy with Aries Cloud Agent
- **Computer Vision**: OpenCV for face detection and processing
- **Authentication**: JWT with role-based access control
- **Frontend**: Tailwind CSS with Alpine.js
- **Containerization**: Docker for blockchain ledger

### Key Services

#### Face Recognition Service
```python
# app/services/face_recognition_service.py
- Face detection using Haar Cascades
- Feature extraction with LBPH, HOG, and statistical features
- Similarity comparison for duplicate detection
- Quality assessment and validation
```

#### Blockchain Integration Service
```python
# app/services/blockchain_init.py
- Automatic Docker container management
- Indy ledger connection and setup
- Government DID creation and management
- Credential schema and definition registration
```

#### User Management Service
```python
# app/services/user_service.py
- Citizen registration and profile management
- Government user creation and role assignment
- JWT token generation and validation
```

### Security Features

- **Biometric Duplicate Prevention**: Advanced face similarity matching
- **Blockchain Anchoring**: Tamper-proof credential storage
- **Role-Based Access Control**: Citizen/Government/Verifier roles
- **Audit Logging**: Complete action tracking
- **Password Security**: bcrypt hashing with salt
- **JWT Security**: Signed tokens with expiration

## 🎨 User Interface

### Ethiopian Cultural Design

- **Color Scheme**: Green (#0F9D58), Yellow (#F4B400), Red (#DB4437)
- **Ethiopian Flag**: Integrated throughout the interface
- **Typography**: Support for Amharic text elements
- **Responsive Design**: Works on desktop, tablet, and mobile

### Key Pages

1. **Landing Page** (`/`) - System overview and navigation
2. **Signup Flow** (`/signup/`) - 3-step face-based registration
3. **Dashboard** (`/dashboard/page`) - Citizen service portal
4. **Government Portal** - Administrative interface
5. **Verification Pages** - Credential validation interface

## 🚀 Deployment

### Local Development

```bash
# Start the complete system
python app.py

# Development with auto-reload
export FLASK_ENV=development
flask run --host=0.0.0.0 --port=5003
```

### Production Deployment

```bash
# Set production environment variables
export FLASK_ENV=production
export MONGO_URI=mongodb://prod-server:27017/digital_id
export LEDGER_GENESIS_URL=https://prod-ledger.ethiopia.gov.et/genesis

# Use production WSGI server
gunicorn -w 4 -b 0.0.0.0:5003 app:app
```

### Docker Deployment

```bash
# Build application container
docker build -t ethiopian-digital-id .

# Run with docker-compose (includes ledger)
docker-compose up -d
```

## 🔧 Configuration

### Environment Variables

```bash
# Database
MONGO_URI=mongodb://localhost:27017/digital_id

# Security
JWT_SECRET_KEY=your-secret-key
JWT_ACCESS_TOKEN_EXPIRES=3600

# Blockchain
LEDGER_GENESIS_URL=http://localhost:9000/genesis
BLOCKCHAIN_WALLET_KEY=ethiopian_wallet_key_2024
ISSUER_SEED=000000000000000000Ethiopian01

# Application
FLASK_ENV=development
DEBUG=True
```

### CLI Commands

```bash
# Check blockchain status
flask ledger-status

# Initialize blockchain manually
flask init-blockchain

# Create test users
flask create-test-users

# Database operations
flask init-db
flask reset-db
```

## 🧪 Testing

### Automated Tests

```bash
# Run unit tests
python -m pytest tests/

# Run integration tests
python -m pytest tests/integration/

# Test blockchain functionality
python -m pytest tests/blockchain/
```

### Manual Testing

```bash
# Test complete signup flow
curl -X POST http://localhost:5003/signup/ \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Test",
    "last_name": "User",
    "email": "test@example.com",
    "password": "TestPass123",
    "nationality": "Ethiopian",
    "date_of_birth": "1990-01-01",
    "photo": "data:image/jpeg;base64,..."
  }'
```

## 🤝 Contributing

We welcome contributions to the Ethiopian Digital ID Portal! Please follow these guidelines:

### Development Setup

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes with tests
4. Run the test suite: `pytest`
5. Submit a pull request

### Code Standards

- Follow PEP 8 for Python code
- Use type hints where appropriate
- Add docstrings for all functions and classes
- Write comprehensive tests for new features
- Update documentation for API changes

### Reporting Issues

Please use the GitHub issue tracker to report bugs or request features:
- Include detailed reproduction steps
- Provide system information (OS, Python version, etc.)
- Attach relevant logs or screenshots

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Hyperledger Indy Community** for blockchain infrastructure
- **OpenCV Team** for computer vision capabilities
- **Flask Community** for the excellent web framework
- **Ethiopian Government** for digital identity requirements
- **Contributors** who help improve this platform

## 📞 Support

For support and questions:

- **Email**: support@ethiopian-digital-id.gov.et
- **Documentation**: [Wiki](../../wiki)
- **Issues**: [GitHub Issues](../../issues)
- **Community**: [Discussions](../../discussions)

## 🔮 Roadmap

### Phase 1: Core Platform ✅
- [x] Face-based registration system
- [x] Blockchain integration with Indy
- [x] Government service integration
- [x] Mobile-responsive interface

### Phase 2: Advanced Features 🚧
- [ ] Mobile application
- [ ] QR code credential sharing
- [ ] Cross-border credential recognition
- [ ] Advanced analytics dashboard

### Phase 3: Ecosystem Integration 📋
- [ ] Bank integration APIs
- [ ] Healthcare system connection
- [ ] Education credential issuance
- [ ] Driver's license integration

---

**🇪🇹 Built with pride for Ethiopia's digital future**

*Empowering citizens with secure, verifiable, and self-sovereign digital identities.*
