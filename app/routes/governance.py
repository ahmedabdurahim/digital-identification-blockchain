"""
Governance Blueprint: Handles revocation registry and wallet recovery.
"""
from flask import Blueprint, jsonify

governance_bp = Blueprint('governance', __name__, url_prefix='/governance')


@governance_bp.route('/ping', methods=['GET'])
def ping():
    """Simple ping endpoint for governance."""
    return jsonify({
        'status': 'success',
        'message': 'Governance service is running'
    }), 200


# TODO: Add logic for revocation registry and wallet recovery
