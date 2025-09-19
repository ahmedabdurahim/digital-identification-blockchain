"""
DID Model: Represents a decentralized identifier anchored on blockchain.
"""
from app.services.extensions import db

class DID(db.Model):
    __tablename__ = 'dids'
    id = db.Column(db.Integer, primary_key=True)
    did = db.Column(db.String(128), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    metadata_uri = db.Column(db.String(256))  # IPFS or encrypted URI

    def __repr__(self):
        return f"<DID {self.did}>"
