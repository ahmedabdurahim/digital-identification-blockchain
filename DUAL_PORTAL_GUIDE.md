# 🇪🇹 Ethiopian Digital Identity - Dual Portal System

## Overview

This system provides two separate portals for managing Ethiopian digital identities:

1. **Admin Portal** (Port 5001) - For government officials to register citizens
2. **User Portal** (Port 5000) - For citizens to access their digital identity

Both portals integrate with Algorand blockchain for secure, tamper-proof identity storage.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- MongoDB running on localhost:27017
- Internet connection (for Algorand TestNet)

### Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

---

## 🏛️ Admin Portal (Port 5001)

### Starting the Admin Portal

```bash
python admin_app.py
```

The admin portal will be available at: **http://localhost:5001/admin/login**

### Default Admin Credentials

- **Username:** `admin`
- **Password:** `admin123`

> ⚠️ **Security Note:** Change these credentials in production! Update `app/routes/admin_portal.py` with proper database-backed authentication.

### Features

1. **User Registration**
   - Fill in citizen details (name, DOB, nationality, email, password)
   - Capture photo via webcam
   - Automatic face duplicate detection
   - Automatic Algorand account creation
   - Automatic blockchain funding (TestNet)
   - Identity hash stored on Algorand blockchain

2. **ID Card Generation**
   - Automatic generation after registration
   - PDF download with official Ethiopian design
   - QR code for blockchain verification
   - Printable format

3. **User Management**
   - View all registered users
   - Track blockchain transactions
   - Monitor registration statistics

### Workflow

```
Admin Login → Dashboard → Register User → Capture Photo → Submit
                                              ↓
                          Blockchain Integration (Algorand)
                                              ↓
                          Success → Download ID Card (PDF)
```

---

## 👤 User Portal (Port 5000)

### Starting the User Portal

```bash
python app.py
```

The user portal will be available at: **http://localhost:5000/portal/login**

### User Access

Citizens log in using the email and password created during admin registration.

### Features

1. **Personal Dashboard**
   - View profile information
   - See photo and National ID
   - Access blockchain details (Algorand address, transaction ID)
   - Link to Algorand Explorer

2. **Profile Information**
   - Full name
   - Date of birth
   - Nationality
   - Email
   - Account status
   - Member since date

3. **Blockchain Verification**
   - View Algorand public address
   - See transaction ID for identity hash
   - Direct link to TestNet explorer

4. **Future Sections** (Placeholders)
   - Banks integration
   - Government summons
   - Penalties and fines
   - Tax information

### Workflow

```
User Login → Dashboard → View Profile → Verify on Blockchain
```

---

## 🔗 Blockchain Integration

### Algorand TestNet

Both portals use **Algorand TestNet** for blockchain operations:

- **Network:** TestNet
- **Explorer:** https://testnet.algoexplorer.io
- **API:** Public Algorand nodes

### What's Stored on Blockchain

For each registered user:
- **Hash** of identity data (SHA-256)
- **Transaction note** containing hashed personal info
- **Public address** stored in MongoDB
- **Transaction ID** for audit trail

### Automatic Funding

New accounts are automatically funded via:
1. TestNet dispenser APIs (primary)
2. Government treasury account (fallback)

Configure funding in `.env`:
```env
ENABLE_AUTO_FUNDING=true
TESTNET_AUTO_FUND=true
TREASURY_PRIVATE_KEY=<your_key>
```

---

## 📋 Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
# Flask
SECRET_KEY=your-secret-key-here
FLASK_ENV=development

# MongoDB
MONGO_URI=mongodb://localhost:27017/ethiopian_digital_id

# JWT
JWT_SECRET_KEY=your-jwt-secret-here

# Algorand
ALGOD_API_URL=https://testnet-api.algonode.cloud
ALGOD_API_TOKEN=
ALGORAND_NETWORK=TestNet

# Funding
ENABLE_AUTO_FUNDING=true
TESTNET_AUTO_FUND=true
TREASURY_FUNDING_AMOUNT_MICRO_ALGOS=200000
```

---

## 🆔 ID Card Generation

### PDF Format

Generated ID cards include:
- **Ethiopian flag** colors (green, yellow, red)
- **User photo** (passport size)
- **Personal details** (name, DOB, nationality, ID number)
- **QR code** with blockchain verification data
- **Algorand address** (truncated)
- **Official watermark**

### Downloading ID Cards

Two options:
1. **PDF Download** - High-quality printable PDF
2. **HTML Preview** - Browser preview before downloading

### QR Code Content

The QR code contains:
```
ETH-DID:<national_id>|ALGO:<algorand_address>
```

Scan to verify identity on the blockchain.

---

## 🔐 Security Features

### Password Security
- All passwords hashed with bcrypt
- Minimum complexity requirements
- Never stored in plaintext

### Blockchain Security
- Private keys never stored in database
- Only public addresses persisted
- Identity data hashed before blockchain storage

### Face Recognition
- Duplicate detection during registration
- Prevents multiple registrations
- LBPH + statistical feature extraction

### Session Management
- JWT tokens with expiration
- Secure cookie handling
- Role-based access control

---

## 🧪 Testing

### Test Admin Registration

1. Start admin portal: `python admin_app.py`
2. Login with admin/admin123
3. Register a test user with webcam photo
4. Download the generated ID card
5. Verify blockchain transaction on TestNet explorer

### Test User Login

1. Start user portal: `python app.py`
2. Login with the email/password you registered
3. View dashboard and verify blockchain info
4. Click "View on Algorand Explorer" to see transaction

---

## 📊 Running Both Portals Simultaneously

### Terminal 1 - Admin Portal
```bash
python admin_app.py
```

### Terminal 2 - User Portal
```bash
python app.py
```

Now you have:
- Admin Portal: http://localhost:5001/admin/login
- User Portal: http://localhost:5000/portal/login

---

## 🛠️ Troubleshooting

### Port Already in Use

If port 5000 or 5001 is busy:

**admin_app.py:**
```python
app.run(host='0.0.0.0', port=5001, debug=True)  # Change port here
```

**app.py:**
```python
app.run(debug=True)  # Default port 5000, or use port=<number>
```

### Blockchain Funding Failed

If automatic funding fails:
1. Check internet connection
2. Verify Algorand TestNet is accessible
3. Manually fund treasury account
4. Use TestNet dispenser: https://testnet.algoexplorer.io/dispenser

### MongoDB Connection Error

Ensure MongoDB is running:
```bash
# Windows (if installed as service)
net start MongoDB

# Or start manually
mongod --dbpath <path_to_data>
```

### Camera Not Working

Browser permissions required:
1. Allow camera access when prompted
2. Use HTTPS in production
3. Check browser compatibility (Chrome/Firefox recommended)

---

## 🚀 Production Deployment

### Security Checklist

- [ ] Change admin credentials
- [ ] Use strong SECRET_KEY and JWT_SECRET_KEY
- [ ] Enable HTTPS
- [ ] Switch to Algorand MainNet
- [ ] Fund treasury account with real ALGO
- [ ] Set up proper MongoDB authentication
- [ ] Use environment-specific configs
- [ ] Implement rate limiting
- [ ] Add CSRF protection
- [ ] Set up monitoring and logging

### Recommended Production Setup

- **Web Server:** Gunicorn + Nginx
- **Database:** MongoDB Atlas or self-hosted with auth
- **SSL:** Let's Encrypt certificates
- **Blockchain:** Algorand MainNet with proper key management
- **Hosting:** Cloud VM (AWS, Azure, DigitalOcean)

---

## 📝 API Endpoints

### Admin Portal

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/login` | Admin login page |
| POST | `/admin/login` | Authenticate admin |
| GET | `/admin/dashboard` | Registration dashboard |
| POST | `/admin/register-user` | Register new user |
| GET | `/admin/generate-id-card/<user_id>` | Download PDF card |
| GET | `/admin/id-card-preview/<user_id>` | Preview HTML card |
| GET | `/admin/users` | List all users |
| GET | `/admin/logout` | Logout admin |

### User Portal

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/portal/login` | User login page |
| POST | `/portal/login` | Authenticate user |
| GET | `/portal/dashboard` | User dashboard page |
| GET | `/portal/profile` | Get user profile (JWT) |

---

## 🤝 Contributing

To extend this system:

1. **Add new admin features** → Edit `app/routes/admin_portal.py`
2. **Add user features** → Edit `app/routes/user_portal.py`
3. **Modify ID card design** → Edit `app/services/id_card_service.py`
4. **Change blockchain logic** → Edit `app/services/algorand_service.py`

---

## 📞 Support

For issues or questions:
- Check logs in the console output
- Review MongoDB for data integrity
- Verify Algorand transactions on TestNet explorer
- Check browser console for frontend errors

---

## 📜 License

Ethiopian Digital Identity System - Government Use

---

**Built with ❤️ for Ethiopia 🇪🇹** 