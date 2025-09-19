"""
Verifier Blueprint: Handles credential verification.
"""
from flask import Blueprint, jsonify

verifiers_bp = Blueprint('verifiers', __name__, url_prefix='/verifiers')


@verifiers_bp.route('/ping', methods=['GET'])
def ping():
    """Simple ping endpoint for verifiers."""
    return jsonify({
        'status': 'success',
        'message': 'Verifiers service is running'
    }), 200


# TODO: Add logic for credential verification
