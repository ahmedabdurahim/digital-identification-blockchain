# System Architecture: Decentralized Digital Identity Management System

## 3.1.3 Software Architecture

As we have been repeatedly discussing throughout this project's documentation process, the goal of our system project is to develop a decentralized digital identification management system leveraging blockchain technology. It provides secure creation, storage, issuance, and verification of decentralized identifiers (DIDs) and verifiable credentials (VCs), ensuring user privacy, data integrity, and trust without centralized intermediaries. We have chosen to design both a web application and a mobile app using **Layered Architecture**, which separates concerns into distinct layers, each responsible for a particular part of the system. This architecture ensures the scalability, maintainability, and flexibility of the system while enabling efficient data collection and storage.

---

## 3.1.3.1 Overview of the Architecture

The Ethiopian National Digital Identity Management System is built on a **modular layered architecture** that promotes separation of concerns, maintainability, and extensibility. The system architecture is divided into six distinct layers, each serving specific functions while maintaining clear interfaces with adjacent layers.

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER (Layer 1)                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐ │
│  │   Web UI     │  │  Mobile App  │  │  Admin Panel │  │  REST API   │ │
│  │ (Flask HTML) │  │   (Future)   │  │  Dashboard   │  │  Endpoints  │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └─────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                    APPLICATION LAYER (Layer 2)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐ │
│  │ Auth Routes  │  │ User Portal  │  │ Admin Portal │  │ Gov Services│ │
│  │ (JWT Auth)   │  │   Routes     │  │   Routes     │  │   Routes    │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └─────────────┘ │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐ │
│  │  Credential  │  │  Governance  │  │  Verifiers   │  │   Issuers   │ │
│  │   Routes     │  │   Routes     │  │   Routes     │  │   Routes    │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └─────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                    BUSINESS LOGIC LAYER (Layer 3)                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐ │
│  │    User      │  │  Credential  │  │     DID      │  │  Blockchain │ │
│  │   Service    │  │   Service    │  │   Service    │  │   Service   │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └─────────────┘ │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐ │
│  │    Face      │  │   ID Card    │  │   Algorand   │  │   Funding   │ │
│  │ Recognition  │  │   Service    │  │   Service    │  │   Service   │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └─────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                    DATA ACCESS LAYER (Layer 4)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐ │
│  │     User     │  │  Credential  │  │     DID      │  │  Government │ │
│  │    Model     │  │    Model     │  │    Model     │  │    Model    │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └─────────────┘ │
│  ┌──────────────┐  ┌──────────────┐                                     │
│  │    Audit     │  │  Blockchain  │                                     │
│  │    Model     │  │    Models    │                                     │
│  └──────────────┘  └──────────────┘                                     │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                   BLOCKCHAIN ABSTRACTION LAYER (Layer 5)                │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                    Blockchain Provider Interface                 │    │
│  │               (Abstract Base for Multiple Implementations)       │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  ┌────────────────────────┐              ┌────────────────────────┐    │
│  │   Algorand Provider    │              │  Hyperledger Provider  │    │
│  │                        │              │                        │    │
│  │  • Account Creation    │              │  • DID Management      │    │
│  │  • Transaction Mgmt    │              │  • Credential Schema   │    │
│  │  • Note-based Storage  │              │  • Proof Generation    │    │
│  │  • TestNet/MainNet     │              │  • Indy Ledger         │    │
│  │  • Funding Service     │              │  • Aries Cloud Agent   │    │
│  └────────────────────────┘              └────────────────────────┘    │
│                                                                         │
│  ┌────────────────────────┐                                             │
│  │    Mock Provider       │      (For testing and development)          │
│  │  • Local Simulation    │                                             │
│  │  • No External Deps    │                                             │
│  └────────────────────────┘                                             │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                    INFRASTRUCTURE LAYER (Layer 6)                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐ │
│  │   MongoDB    │  │   Algorand   │  │  Hyperledger │  │   Docker    │ │
│  │   Database   │  │   Network    │  │     Indy     │  │  Containers │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └─────────────┘ │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                  │
│  │   Security   │  │    Logging   │  │   Monitoring │                  │
│  │   Services   │  │   Services   │  │   Services   │                  │
│  └──────────────┘  └──────────────┘  └──────────────┘                  │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3.1.3.2 Detailed Layer Descriptions

### Layer 1: Presentation Layer

The **Presentation Layer** serves as the interface between users and the system. It handles all user interactions, rendering views, and API communications.

#### Components:

**1. Web Application Interface**
- Built using Flask templating engine with Jinja2
- Responsive design using Tailwind CSS
- Ethiopian cultural branding with flag colors (Green, Yellow, Red)
- Multi-language support (English and Amharic elements)

**2. REST API Endpoints**
- RESTful API architecture following OpenAPI standards
- JSON-based request/response format
- JWT-based authentication for secure API access
- Rate limiting and request validation

**3. Admin Dashboard**
- Separate portal running on port 5001
- Government official access for user management
- Credential issuance interface
- System monitoring and analytics

**4. User Portal**
- Main citizen-facing portal on port 5000
- Progressive signup flow with face verification
- Dashboard for credential management
- Government service access

**Key Features:**
- Real-time validation and feedback
- Progressive Web App (PWA) capabilities
- Accessibility compliance (WCAG 2.1)
- Mobile-responsive design

---

### Layer 2: Application Layer (Route Controllers)

The **Application Layer** contains the business logic controllers that handle HTTP requests, route them to appropriate services, and manage application workflows.

#### Blueprint Structure:

**1. Authentication Routes (`app/routes/auth.py`)**
- User registration and login
- JWT token generation and validation
- Password reset functionality
- Session management

**2. User Portal Routes (`app/routes/user_portal.py`)**
- Citizen dashboard access
- Profile management
- Credential viewing and management
- Service request handling

**3. Admin Portal Routes (`app/routes/admin_portal.py`)**
- Government official authentication
- User management interface
- System configuration
- Audit log viewing

**4. Credential Routes (`app/routes/credentials.py`)**
- Credential issuance requests
- Credential verification
- Credential revocation
- Credential history tracking

**5. Government Services Routes (`app/routes/government_services.py`)**
- Bill management
- Penalty issuance
- Service delivery tracking
- Citizen service requests

**6. Governance Routes (`app/routes/governance.py`)**
- System policy management
- Role-based access control
- Compliance monitoring

**7. Issuer Routes (`app/routes/issuers.py`)**
- Credential issuer registration
- Issuer DID management
- Schema creation and management

**8. Verifier Routes (`app/routes/verifiers.py`)**
- Credential verification interface
- Proof request creation
- Verification result logging

#### Request Flow:
```
HTTP Request → Route Handler → Input Validation → 
Service Layer Call → Response Formatting → HTTP Response
```

---

### Layer 3: Business Logic Layer (Services)

The **Business Logic Layer** contains the core business logic and orchestrates operations across different domains. This layer is independent of the presentation layer and can be reused across different interfaces.

#### Core Services:

**1. User Service (`app/models/user.py` - UserService)**

Handles all user-related operations including registration, authentication, and profile management.

```python
Key Operations:
- create_citizen(email, password, profile_data)
- create_government_user(email, password, name, department)
- authenticate_user(email, password)
- update_face_hash(user_id, face_hash)
- get_user_by_national_id(national_id)
- generate_unique_national_id(country_code)
```

Features:
- National ID generation (Format: ET + YYYY + 8 digits)
- Password hashing using Werkzeug security
- Comprehensive citizen profile management
- Role-based user types (citizen, government, admin)

**2. Face Recognition Service (`app/services/face_recognition_service.py`)**

Provides biometric authentication and duplicate detection capabilities.

```python
Key Operations:
- detect_face(image_data)
- compute_face_hash(image_data)
- compare_faces(face_hash1, face_hash2)
- check_for_duplicate(face_hash)
- validate_face_quality(image_data)
```

Features:
- Face detection using OpenCV Haar Cascades
- Feature extraction (LBPH, HOG, statistical features)
- Similarity matching for duplicate prevention
- Quality assessment and validation
- Privacy-preserving hash storage

**3. Blockchain Service (Multiple Implementations)**

This service provides an abstraction layer for blockchain operations, allowing the system to work with different blockchain platforms.

**Current Implementation: Algorand (`app/services/algorand_service.py`)**

```python
Key Operations:
- create_user_account(user_data)
- store_identity_record(user_id, identity_data)
- verify_identity(address)
- get_account_balance(address)
- update_identity_record(address, update_data)
```

Features:
- Account creation and management
- Transaction handling on TestNet/MainNet
- Note field for metadata storage
- Automatic funding service for new accounts
- Network health monitoring

**Alternative Implementation: Hyperledger Indy (Architectural Option)**

```python
Key Operations (Design):
- create_did(seed)
- register_schema(schema_definition)
- create_credential_definition(schema_id)
- issue_credential(holder_did, credential_data)
- verify_proof(proof_request, proof_data)
```

Features:
- W3C DID compliant identifiers
- Verifiable credentials with ZKP
- Credential schema management
- Privacy-preserving proofs
- Decentralized ledger storage

**4. Credential Service (`app/models/credential.py` - CredentialService)**

Manages verifiable credentials throughout their lifecycle.

```python
Key Operations:
- issue_credential(holder_did, issuer_did, credential_type, data)
- verify_credential(credential_id)
- revoke_credential(credential_id)
- get_user_credentials(user_id)
- add_verification_record(credential_id, verifier_did, result)
```

Features:
- Credential issuance workflow
- Expiration date management
- Revocation status tracking
- Verification history logging
- Multiple credential types support

**5. DID Service (`app/blockchain/did_service.py`)**

Handles Decentralized Identifier (DID) operations.

```python
Key Operations:
- create_did(user_id, method)
- resolve_did(did_string)
- update_did_document(did, document)
- deactivate_did(did)
```

Features:
- DID creation following W3C standards
- DID document management
- Method-agnostic DID operations
- DID resolution and verification

**6. ID Card Service (`app/services/id_card_service.py`)**

Generates digital and printable ID cards.

```python
Key Operations:
- generate_id_card(user_data)
- create_qr_code(data)
- render_card_template(user_profile)
```

Features:
- Digital ID card generation
- QR code embedding
- Ethiopian flag and branding
- PDF export capability

**7. Algorand Funding Service (`app/services/algorand_funding_service.py`)**

Manages automatic account funding on Algorand network.

```python
Key Operations:
- fund_new_user_account(address, user_data)
- check_funding_eligibility(address)
- track_funding_requests(address)
```

Features:
- Automatic TestNet funding
- Treasury-based MainNet funding
- Rate limiting and cooldown periods
- Funding history tracking

---

### Layer 4: Data Access Layer (Models)

The **Data Access Layer** provides an abstraction over data storage and retrieval operations. It uses MongoDB as the primary database with document-oriented data models.

#### Data Models:

**1. User Model (`app/models/user.py`)**

```python
@dataclass
class User:
    email: str
    password_hash: str
    profile: CitizenProfile
    did_id: Optional[str]
    role: str  # citizen, government, admin
    created_at: datetime
    is_verified: bool
    verification_level: str
    metadata: Dict[str, Any]

@dataclass
class CitizenProfile:
    first_name: str
    last_name: str
    middle_name: Optional[str]
    date_of_birth: Optional[date]
    gender: Optional[str]
    street_address: Optional[str]
    city: Optional[str]
    region: Optional[str]
    country: str = "ET"
    phone: Optional[str]
    national_id: Optional[str]
    face_hash: Optional[str]
```

**2. Credential Model (`app/models/credential.py`)**

```python
@dataclass
class VerifiableCredential:
    credential_id: str
    holder_did: str
    issuer_did: str
    credential_type: str
    credential_data: Dict[str, Any]
    issue_date: datetime
    expiry_date: Optional[datetime]
    is_revoked: bool
    verification_history: List[Dict[str, Any]]
```

**3. DID Model (`app/models/did.py`)**

```python
@dataclass
class DID:
    did: str
    controller: str
    verification_method: List[Dict]
    authentication: List[str]
    service_endpoints: List[Dict]
    created_at: datetime
    updated_at: datetime
```

**4. Government Model (`app/models/government.py`)**

Manages government-specific data including bills, penalties, and services.

**5. Audit Model (`app/models/audit.py`)**

Tracks all system operations for compliance and security monitoring.

```python
@dataclass
class AuditLog:
    user_id: str
    action: str
    resource: str
    timestamp: datetime
    ip_address: str
    result: str
    metadata: Dict[str, Any]
```

#### MongoDB Collections:

- `users` - Citizen and government user accounts
- `credentials` - Verifiable credentials
- `dids` - Decentralized identifiers
- `audit_logs` - System audit trail
- `government_services` - Bills, penalties, services
- `verification_records` - Credential verification history

---

### Layer 5: Blockchain Abstraction Layer

The **Blockchain Abstraction Layer** provides a unified interface for interacting with different blockchain platforms. This design allows the system to be blockchain-agnostic and supports multiple implementations.

#### Architecture Philosophy

The system implements a **provider pattern** that abstracts blockchain-specific operations behind a common interface. This approach offers several advantages:

1. **Flexibility**: Easy to switch between blockchain platforms
2. **Testability**: Mock provider for testing without external dependencies
3. **Extensibility**: New blockchain platforms can be added without changing business logic
4. **Vendor Independence**: Not locked into a single blockchain vendor

#### Provider Interface (`app/blockchain/providers/base.py`)

```python
class BlockchainProvider(ABC):
    """Abstract base class for blockchain providers"""
    
    @abstractmethod
    def initialize(self) -> bool:
        """Initialize blockchain connection"""
        pass
    
    @abstractmethod
    def create_identity(self, user_data: Dict) -> Dict:
        """Create a new identity on blockchain"""
        pass
    
    @abstractmethod
    def store_credential(self, credential_data: Dict) -> str:
        """Store credential on blockchain"""
        pass
    
    @abstractmethod
    def verify_credential(self, credential_id: str) -> bool:
        """Verify credential authenticity"""
        pass
    
    @abstractmethod
    def revoke_credential(self, credential_id: str) -> bool:
        """Revoke a credential"""
        pass
```

#### Implementation 1: Algorand Provider

**Algorand** is a pure proof-of-stake blockchain that provides high throughput, instant finality, and low transaction costs. It is particularly suitable for digital identity applications due to its:

- **Performance**: 1,000+ TPS with sub-5-second finality
- **Cost**: Minimal transaction fees (0.001 ALGO per transaction)
- **Simplicity**: Easy account creation and management
- **Reliability**: No forks, guaranteed transaction ordering

**Implementation Details:**

```python
# app/services/algorand_service.py

class AlgorandService:
    def __init__(self):
        self.algod_client = algod.AlgodClient(
            algod_token=Config.ALGOD_API_TOKEN,
            algod_address=Config.ALGOD_API_URL
        )
        self.network = Config.ALGORAND_NETWORK  # TestNet or MainNet
    
    def create_user_account(self, user_data: Dict) -> Dict:
        """
        Create Algorand account for user
        Returns: {
            'address': str,
            'private_key': str,
            'network': str,
            'created_at': datetime
        }
        """
        private_key, address = account.generate_account()
        
        # Fund account if on TestNet
        if self.network == 'TestNet':
            self.fund_account(address, amount_algos=0.2)
        
        return {
            'address': address,
            'private_key': private_key,  # Encrypted before storage
            'network': self.network,
            'created_at': datetime.utcnow()
        }
    
    def store_identity_record(self, user_id: str, identity_data: Dict) -> str:
        """
        Store identity record as transaction note
        Algorand transactions can include up to 1KB of note data
        """
        note = json.dumps(identity_data).encode()
        
        params = self.algod_client.suggested_params()
        txn = transaction.PaymentTxn(
            sender=user_address,
            sp=params,
            receiver=user_address,  # Self-transaction
            amt=0,  # No ALGO transfer
            note=note
        )
        
        signed_txn = txn.sign(private_key)
        tx_id = self.algod_client.send_transaction(signed_txn)
        
        return tx_id
```

**Use Cases:**
- User account creation with blockchain addresses
- Transaction-based identity record storage
- Immutable audit trail of identity changes
- Decentralized identity verification

**Advantages:**
- Fast transaction finality
- Low operational costs
- Simple integration
- Active ecosystem

**Limitations:**
- Note field size limited to 1KB
- No built-in DID/VC standards (custom implementation required)
- Less privacy features compared to ZKP-based systems

#### Implementation 2: Hyperledger Indy Provider

**Hyperledger Indy** is a distributed ledger purpose-built for decentralized identity. It provides native support for W3C DIDs and Verifiable Credentials with privacy-preserving features.

**Key Features:**
- **W3C Standards**: Native DID and VC support
- **Zero-Knowledge Proofs**: Privacy-preserving credential verification
- **Credential Schema**: Structured credential definitions
- **Revocation Registries**: Efficient credential revocation
- **Selective Disclosure**: Share only necessary attributes

**Implementation Architecture:**

```python
# app/blockchain/providers/indy_provider.py (Architectural Design)

class IndyProvider(BlockchainProvider):
    def __init__(self):
        self.pool_handle = None
        self.wallet_handle = None
        self.government_did = None
        self.schema_id = None
        self.cred_def_id = None
    
    async def initialize(self) -> bool:
        """Initialize Indy ledger connection"""
        # Connect to Indy pool
        pool_config = json.dumps({"genesis_txn": "/path/to/genesis.txn"})
        await pool.create_pool_ledger_config("ethiopian_pool", pool_config)
        self.pool_handle = await pool.open_pool_ledger("ethiopian_pool", None)
        
        # Create/open wallet
        wallet_config = json.dumps({"id": "ethiopian_wallet"})
        wallet_credentials = json.dumps({"key": "wallet_key"})
        await wallet.create_wallet(wallet_config, wallet_credentials)
        self.wallet_handle = await wallet.open_wallet(wallet_config, wallet_credentials)
        
        # Create government DID (issuer)
        self.government_did, gov_verkey = await did.create_and_store_my_did(
            self.wallet_handle,
            json.dumps({"seed": "000000000000000000Ethiopian01"})
        )
        
        # Register schema
        await self._register_schema()
        
        return True
    
    async def _register_schema(self):
        """Register credential schema on ledger"""
        schema = {
            "name": "Ethiopian-Digital-ID",
            "version": "1.0",
            "attributes": [
                "first_name", "middle_name", "last_name",
                "national_id", "date_of_birth", "nationality",
                "face_hash", "issued_date", "issuer_did"
            ]
        }
        
        schema_id, schema_json = await anoncreds.issuer_create_schema(
            self.government_did,
            schema["name"],
            schema["version"],
            json.dumps(schema["attributes"])
        )
        
        # Write schema to ledger
        schema_request = await ledger.build_schema_request(
            self.government_did,
            schema_json
        )
        await ledger.sign_and_submit_request(
            self.pool_handle,
            self.wallet_handle,
            self.government_did,
            schema_request
        )
        
        self.schema_id = schema_id
        
        # Create credential definition
        cred_def_id, cred_def_json = await anoncreds.issuer_create_and_store_credential_def(
            self.wallet_handle,
            self.government_did,
            schema_json,
            "ethiopian-cred-def",
            "CL",  # Camenisch-Lysyanskaya signatures
            json.dumps({"support_revocation": True})
        )
        
        self.cred_def_id = cred_def_id
    
    async def create_identity(self, user_data: Dict) -> Dict:
        """Create DID for citizen"""
        citizen_did, citizen_verkey = await did.create_and_store_my_did(
            self.wallet_handle,
            json.dumps({})  # Random DID generation
        )
        
        return {
            "did": citizen_did,
            "verkey": citizen_verkey,
            "method": "indy",
            "network": "ethiopian-network"
        }
    
    async def issue_credential(self, holder_did: str, credential_data: Dict) -> str:
        """Issue verifiable credential to citizen"""
        # Create credential offer
        cred_offer_json = await anoncreds.issuer_create_credential_offer(
            self.wallet_handle,
            self.cred_def_id
        )
        
        # Citizen creates credential request (normally done on holder side)
        cred_req_json, cred_req_metadata = await anoncreds.prover_create_credential_req(
            self.wallet_handle,
            holder_did,
            cred_offer_json,
            cred_def_json,
            master_secret_id
        )
        
        # Issue credential
        cred_values = {
            "first_name": {"raw": credential_data["first_name"], "encoded": "..."},
            "last_name": {"raw": credential_data["last_name"], "encoded": "..."},
            "national_id": {"raw": credential_data["national_id"], "encoded": "..."},
            # ... other attributes
        }
        
        cred_json, cred_revoc_id, revoc_reg_delta_json = await anoncreds.issuer_create_credential(
            self.wallet_handle,
            cred_offer_json,
            cred_req_json,
            json.dumps(cred_values),
            revoc_reg_id,
            blob_storage_reader_handle
        )
        
        # Store credential (holder side)
        await anoncreds.prover_store_credential(
            self.wallet_handle,
            None,  # cred_id
            cred_req_metadata,
            cred_json,
            cred_def_json,
            revoc_reg_def_json
        )
        
        return cred_json
    
    async def verify_credential(self, proof_request: Dict, proof: Dict) -> bool:
        """Verify credential proof with ZKP"""
        verified = await anoncreds.verifier_verify_proof(
            json.dumps(proof_request),
            json.dumps(proof),
            json.dumps(schemas),
            json.dumps(cred_defs),
            json.dumps(rev_reg_defs),
            json.dumps(rev_regs)
        )
        
        return verified
```

**Use Cases:**
- Full W3C DID/VC compliance
- Privacy-preserving credential verification
- Selective attribute disclosure
- Revocable credentials with privacy
- Cross-border identity portability

**Advantages:**
- Purpose-built for identity
- Strong privacy guarantees (ZKP)
- Industry standard compliance
- Rich credential ecosystem
- Government and enterprise adoption

**Limitations:**
- More complex setup and infrastructure
- Requires Indy node network
- Steeper learning curve
- Higher operational overhead

#### Implementation 3: Mock Provider

For development and testing purposes, a mock provider simulates blockchain operations without external dependencies.

```python
# app/blockchain/providers/mock_provider.py

class MockProvider(BlockchainProvider):
    """Mock blockchain provider for testing"""
    
    def __init__(self):
        self.identities = {}
        self.credentials = {}
    
    def create_identity(self, user_data: Dict) -> Dict:
        """Simulate identity creation"""
        mock_did = f"did:mock:{uuid.uuid4()}"
        self.identities[mock_did] = user_data
        return {"did": mock_did, "status": "created"}
    
    def store_credential(self, credential_data: Dict) -> str:
        """Simulate credential storage"""
        cred_id = str(uuid.uuid4())
        self.credentials[cred_id] = credential_data
        return cred_id
```

#### Blockchain Selection Strategy

The system determines which blockchain provider to use based on configuration:

```python
# app/config.py

class Config:
    BLOCKCHAIN_PROVIDER = os.environ.get('BLOCKCHAIN_PROVIDER', 'algorand')
    # Options: 'algorand', 'hyperledger', 'mock'
    
    # Algorand-specific settings
    ALGOD_API_URL = os.environ.get('ALGOD_API_URL', 'https://testnet-api.algonode.cloud')
    ALGORAND_NETWORK = os.environ.get('ALGORAND_NETWORK', 'TestNet')
    
    # Hyperledger-specific settings
    INDY_GENESIS_PATH = os.environ.get('INDY_GENESIS_PATH', '/path/to/genesis.txn')
    INDY_WALLET_KEY = os.environ.get('INDY_WALLET_KEY', 'wallet_key')
```

**Selection Criteria:**

| Feature | Algorand | Hyperledger Indy | Recommendation |
|---------|----------|------------------|----------------|
| DID/VC Standards | Custom | Native W3C | Indy for compliance |
| Privacy (ZKP) | No | Yes | Indy for privacy |
| Transaction Speed | Very Fast (< 5s) | Moderate | Algorand for speed |
| Cost | Very Low | Infrastructure costs | Algorand for economy |
| Setup Complexity | Low | High | Algorand for simplicity |
| Selective Disclosure | No | Yes | Indy for privacy |
| Revocation | Custom | Native | Indy for revocation |
| Government Adoption | Growing | Established | Indy for compliance |

**Current Implementation**: The system currently uses **Algorand** as the primary blockchain provider due to its simplicity, speed, and low cost. However, the architecture is designed to support **Hyperledger Indy** as an alternative, particularly for use cases requiring:
- Full W3C DID/VC compliance
- Zero-knowledge proof capabilities
- Enhanced privacy features
- Government/enterprise-grade requirements

---

### Layer 6: Infrastructure Layer

The **Infrastructure Layer** provides the foundational components that support all other layers.

#### Components:

**1. Database Infrastructure (MongoDB)**

MongoDB serves as the primary data store for:
- User profiles and authentication
- Credential metadata
- Audit logs
- Government service data

Configuration:
```python
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/digitalid')
```

**2. Blockchain Network Infrastructure**

**Algorand TestNet/MainNet:**
- Public API nodes (Algonode)
- Transaction submission
- Account management
- Funding service

**Hyperledger Indy (Alternative):**
- Docker-based node network
- Genesis transaction file
- Validator nodes (4 required minimum)
- Agent framework (Aries Cloud Agent)

**3. Security Infrastructure**

- JWT token management
- Password hashing (Werkzeug/bcrypt)
- Face hash encryption
- HTTPS/TLS certificates
- API rate limiting

**4. Middleware Components**

**Audit Middleware** (`app/middleware/audit_middleware.py`):
```python
class AuditMiddleware:
    """Log all requests for compliance"""
    
    def __init__(self, app):
        self.app = app
        app.before_request(self.log_request)
        app.after_request(self.log_response)
```

**RBAC Middleware**:
- Role validation
- Permission checking
- Access control enforcement

**5. Logging and Monitoring**

```python
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

Features:
- Request/response logging
- Error tracking
- Performance monitoring
- Blockchain transaction tracking

**6. Extensions (`app/extensions.py`)**

```python
from flask_pymongo import PyMongo
from flask_jwt_extended import JWTManager

mongo = PyMongo()
jwt = JWTManager()
```

Manages Flask extensions for:
- Database connectivity
- JWT authentication
- Session management

---

## 3.1.3.3 Data Flow Architecture

### User Registration Flow

```
1. User Interface (Web/Mobile)
        ↓
2. Signup Route (/signup/)
        ↓
3. Face Recognition Service
    - Detect face
    - Compute hash
    - Check for duplicates
        ↓
4. User Service
    - Validate data
    - Generate National ID
    - Hash password
        ↓
5. MongoDB
    - Store user profile
    - Store face hash
        ↓
6. Blockchain Service (Algorand/Indy)
    - Create account/DID
    - Store identity record
        ↓
7. Funding Service (if Algorand)
    - Fund new account
        ↓
8. Response
    - Success status
    - National ID
    - Dashboard access
```

### Credential Issuance Flow

```
1. Government Portal
        ↓
2. Credential Route (/credentials/issue)
        ↓
3. Authorization Check
    - Verify government role
    - Check permissions
        ↓
4. Credential Service
    - Create credential object
    - Generate credential ID
        ↓
5. Blockchain Service
    - [Algorand] Store as transaction note
    - [Indy] Issue verifiable credential
        ↓
6. MongoDB
    - Store credential metadata
    - Link to user
        ↓
7. Notification
    - Notify citizen
    - Update dashboard
```

### Credential Verification Flow

```
1. Verifier Interface
        ↓
2. Verification Request
    - Scan QR code / Enter ID
        ↓
3. Credential Service
    - Retrieve credential
    - Check revocation status
        ↓
4. Blockchain Verification
    - [Algorand] Verify transaction exists
    - [Indy] Verify proof with ZKP
        ↓
5. Response
    - Verification result
    - Credential details (if authorized)
    - Validity status
```

---

## 3.1.3.4 Security Architecture

### Multi-Layer Security

**1. Application Security**
- JWT authentication with expiration
- Role-based access control (RBAC)
- Password strength validation
- Session management

**2. Data Security**
- Password hashing (pbkdf2:sha256)
- Face hash encryption
- MongoDB authentication
- Environment variable secrets

**3. Blockchain Security**
- Algorand: Transaction signatures, account security
- Hyperledger: Cryptographic signatures, ZKP
- Private key encryption
- Secure key storage

**4. Network Security**
- HTTPS/TLS encryption
- API rate limiting
- CORS policy
- Input sanitization

**5. Privacy Protection**
- Face hash instead of raw images
- Minimal data collection
- User consent management
- Right to data deletion (GDPR-like)

---

## 3.1.3.5 Scalability and Performance

### Horizontal Scalability

**Application Layer:**
- Stateless Flask application
- Load balancer distribution
- Multiple app instances

**Database Layer:**
- MongoDB replication
- Sharding for large datasets
- Read replicas

**Blockchain Layer:**
- Algorand: Public network (inherently scalable)
- Hyperledger: Node cluster expansion

### Performance Optimization

**Caching Strategy:**
```python
# Credential schema caching
# User session caching
# Blockchain transaction caching
```

**Database Indexing:**
```javascript
// MongoDB indexes
db.users.createIndex({"email": 1}, {unique: true})
db.users.createIndex({"profile.national_id": 1}, {unique: true})
db.credentials.createIndex({"holder_did": 1})
db.audit_logs.createIndex({"timestamp": -1})
```

**Async Operations:**
- Background credential issuance
- Async blockchain transactions
- Queue-based processing

---

## 3.1.3.6 Deployment Architecture

### Development Environment

```
Local Machine
├── Flask App (port 5000 - User Portal)
├── Flask App (port 5001 - Admin Portal)
├── MongoDB (port 27017)
├── Algorand TestNet (public API)
└── [Optional] Docker Indy Network
```

### Production Environment

```
Cloud Infrastructure (AWS/Azure/GCP)
├── Application Tier
│   ├── Load Balancer
│   ├── Flask App Instances (Auto-scaling)
│   └── Nginx Reverse Proxy
├── Database Tier
│   ├── MongoDB Cluster (Replica Set)
│   └── Redis Cache
├── Blockchain Tier
│   ├── Algorand MainNet Integration
│   └── [Alternative] Private Indy Network
└── Monitoring Tier
    ├── ELK Stack (Logging)
    ├── Prometheus (Metrics)
    └── Grafana (Visualization)
```

### Containerization

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

### Docker Compose

```yaml
version: '3.8'

services:
  web:
    build: .
    ports:
      - "5000:5000"
    environment:
      - MONGO_URI=mongodb://mongo:27017/digitalid
      - BLOCKCHAIN_PROVIDER=algorand
    depends_on:
      - mongo
  
  admin:
    build: .
    command: python admin_app.py
    ports:
      - "5001:5001"
    environment:
      - MONGO_URI=mongodb://mongo:27017/digitalid
    depends_on:
      - mongo
  
  mongo:
    image: mongo:latest
    ports:
      - "27017:27017"
    volumes:
      - mongo-data:/data/db

volumes:
  mongo-data:
```

---

## 3.1.3.7 Technology Stack Summary

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Presentation** | Flask + Jinja2 | Web templating |
| | Tailwind CSS | UI styling |
| | Alpine.js | Client interactivity |
| **Application** | Flask Blueprints | Route organization |
| | Flask-JWT-Extended | Authentication |
| **Business Logic** | Python 3.11+ | Core services |
| | OpenCV | Face recognition |
| | AlgoSDK | Algorand integration |
| | Indy-SDK | Hyperledger integration |
| **Data Access** | PyMongo | MongoDB driver |
| | Dataclasses | Model definitions |
| **Blockchain** | Algorand | Current implementation |
| | Hyperledger Indy | Alternative option |
| | Mock Provider | Testing |
| **Infrastructure** | MongoDB | Primary database |
| | Docker | Containerization |
| | Gunicorn | WSGI server |
| | Nginx | Reverse proxy |

---

## 3.1.3.8 Key Design Patterns

### 1. Factory Pattern
Application creation using factory functions:
```python
def create_app(config_class=Config):
    app = Flask(__name__)
    # Initialize extensions, blueprints
    return app
```

### 2. Blueprint Pattern
Modular route organization:
```python
auth_bp = Blueprint('auth', __name__, url_prefix='/auth')
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')
```

### 3. Service Pattern
Business logic encapsulation:
```python
class UserService:
    def create_citizen(...): ...
    def authenticate_user(...): ...
```

### 4. Provider Pattern
Blockchain abstraction:
```python
class BlockchainProvider(ABC):
    @abstractmethod
    def create_identity(...): ...
```

### 5. Middleware Pattern
Cross-cutting concerns:
```python
class AuditMiddleware:
    def log_request(...): ...
    def log_response(...): ...
```

### 6. Repository Pattern
Data access abstraction via models

### 7. Decorator Pattern
Authentication and authorization:
```python
@jwt_required()
@role_required('government')
def issue_credential():
    ...
```

---

## 3.1.3.9 Advantages of the Layered Architecture

### 1. Separation of Concerns
Each layer has a distinct responsibility, making the codebase easier to understand and maintain.

### 2. Modularity
Components can be developed, tested, and deployed independently.

### 3. Reusability
Business logic services can be reused across different interfaces (web, mobile, API).

### 4. Testability
Each layer can be tested in isolation with mock dependencies.

### 5. Scalability
Layers can be scaled independently based on demand.

### 6. Maintainability
Changes in one layer have minimal impact on others.

### 7. Flexibility
- Blockchain provider can be swapped (Algorand ↔ Hyperledger)
- Database can be changed with minimal impact
- UI can be redesigned without affecting business logic

### 8. Security
Security concerns are addressed at each layer with appropriate controls.

---

## 3.1.3.10 Future Enhancements

### Phase 1: Mobile Application
- Native iOS/Android apps
- Same backend services via REST API
- Mobile-optimized face capture

### Phase 2: Advanced Blockchain Features
- **Algorand**: Smart contracts for automated workflows
- **Hyperledger**: Advanced ZKP scenarios, credential delegation

### Phase 3: Interoperability
- Cross-blockchain credential verification
- International identity standards compliance
- Integration with other national ID systems

### Phase 4: AI/ML Integration
- Fraud detection algorithms
- Anomaly detection in verification patterns
- Predictive analytics for government services

### Phase 5: Enhanced Privacy
- Differential privacy techniques
- Homomorphic encryption for sensitive data
- Self-sovereign identity features

---

## 3.1.3.11 Conclusion

The Ethiopian National Digital Identity Management System employs a robust **six-layer architecture** that ensures scalability, maintainability, flexibility, and security. The **blockchain abstraction layer** with support for multiple providers (Algorand, Hyperledger Indy) provides flexibility in choosing the appropriate blockchain technology based on specific requirements—whether prioritizing speed and cost (Algorand) or W3C compliance and privacy (Hyperledger Indy).

The layered approach enables:
- Clear separation of concerns
- Independent scaling of components
- Easy testing and maintenance
- Future extensibility
- Multiple blockchain provider support

This architecture positions the system as a modern, scalable, and future-proof solution for national digital identity management, capable of serving millions of citizens with security, privacy, and efficiency.

---

**Document Version:** 1.0  
**Last Updated:** October 2025  
**Authors:** Ethiopian Digital Identity Platform Development Team

