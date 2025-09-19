"""
Frontend Blueprint: Serves HTML templates for the digital identity platform.

This blueprint provides routes for serving the web interface including:
- Landing page and registration forms
- Login and dashboard pages
- Camera capture interface
- Government services pages
"""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash

frontend_bp = Blueprint('frontend', __name__, url_prefix='/')


@frontend_bp.route('/')
def index():
    """Landing page with options to register or login."""
    return render_template('index.html')


@frontend_bp.route('/register')
def register():
    """Citizen registration form."""
    return render_template('register.html')


@frontend_bp.route('/login')
def login():
    """Login form."""
    return render_template('login.html')


@frontend_bp.route('/dashboard')
def dashboard():
    """Citizen dashboard (requires login)."""
    # In a real app, you'd check if user is logged in
    return render_template('dashboard.html')


@frontend_bp.route('/camera')
def camera():
    """Camera capture page for photo upload."""
    return render_template('camera.html')


@frontend_bp.route('/government')
def government():
    """Government services page."""
    return render_template('government.html')


@frontend_bp.route('/credentials')
def credentials():
    """Credentials verification page."""
    return render_template('credentials.html') 