"""
Issuer Blueprint: Handles credential issuance and issuer verification.
"""
from flask import Blueprint, jsonify

issuers_bp = Blueprint('issuers', __name__, url_prefix='/issuers')


@issuers_bp.route('/ping', methods=['GET'])
def ping():
    """Simple ping endpoint for issuers."""
    return jsonify({
        'status': 'success',
        'message': 'Issuers service is running'
    }), 200


# TODO: Add logic for issuer verification and credential issuance
