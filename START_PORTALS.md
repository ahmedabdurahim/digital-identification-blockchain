# 🚀 Quick Start - Dual Portal System

## ✅ System Ready!

Your Ethiopian Digital Identity system now has **two separate portals**:

---

## 🏛️ **Admin Portal** - Port 5001

**Start Command:**
```bash
python admin_app.py
```

**Access:**
- URL: **http://localhost:5001/admin/login**
- Username: `admin`
- Password: `admin123`

**What You Can Do:**
- ✅ Register new citizens with webcam photo capture
- ✅ Automatic face duplicate detection
- ✅ Generate Algorand blockchain accounts
- ✅ Download printable PDF ID cards with QR codes
- ✅ View all registered users

---

## 👤 **User Portal** - Port 5000

**Start Command:**
```bash
python app.py
```

**Access:**
- URL: **http://localhost:5000/portal/login**
- Use email and password created during admin registration

**What Users Can Do:**
- ✅ View their digital identity profile
- ✅ See their photo and National ID
- ✅ Access blockchain information (Algorand address, transaction ID)
- ✅ Verify identity on Algorand TestNet Explorer
- ✅ View account status and details

---

## 🔄 Running Both Portals at Once

**Terminal 1:**
```bash
python admin_app.py
# Admin portal runs on port 5001
```

**Terminal 2:**
```bash
python app.py
# User portal runs on port 5000
```

---

## 📋 Complete Workflow

### Step 1: Admin Registers User
1. Open **http://localhost:5001/admin/login**
2. Login with `admin` / `admin123`
3. Fill in citizen details
4. Capture photo with webcam
5. Submit registration
6. Download PDF ID card

### Step 2: User Logs In
1. Open **http://localhost:5000/portal/login**
2. Login with the email/password from Step 1
3. View dashboard with:
   - Personal profile
   - Photo and National ID
   - Algorand blockchain address
   - Transaction ID
4. Click "View on Algorand Explorer" to verify on blockchain

---

## 🔗 Blockchain Integration

- **Network:** Algorand TestNet
- **Auto-funding:** Enabled (new accounts get 0.2 ALGO automatically)
- **Explorer:** https://testnet.algoexplorer.io
- **Identity Storage:** Hash stored on-chain in transaction notes

---

## 📄 ID Card Features

PDF ID cards include:
- 🇪🇹 Ethiopian flag colors
- 📷 User photo
- 🆔 National ID number
- 📅 Date of birth, nationality
- 🔗 QR code with blockchain verification
- 📱 Algorand address
- 🔒 Official watermark

---

## 🆘 Troubleshooting

### MongoDB Not Running
```bash
# Start MongoDB service
net start MongoDB
```

### Port Already in Use
Edit the port number in `admin_app.py` or `app.py`

### Camera Not Working
- Allow camera permissions in browser
- Use Chrome or Firefox
- Check camera is not used by another app

### Blockchain Funding Failed
- Check internet connection
- Verify TestNet is accessible
- Manual funding available via TestNet dispenser

---

## 📖 Full Documentation

See **DUAL_PORTAL_GUIDE.md** for:
- Complete API documentation
- Security configuration
- Production deployment guide
- Advanced features

---

## 🎯 Key Files Created

- `admin_app.py` - Admin portal server
- `app/routes/admin_portal.py` - Admin routes
- `app/routes/user_portal.py` - User routes
- `app/services/id_card_service.py` - PDF/QR generation
- `app/services/algorand_funding_service.py` - Auto-funding
- `app/templates/admin/` - Admin templates
- `app/templates/user_dashboard.html` - User dashboard
- `app/templates/login.html` - User login

---

**🇪🇹 Built for Ethiopia with Algorand Blockchain Integration** 