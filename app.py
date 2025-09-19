"""
Entry point for Blockchain-Based Digital Identity Platform
Uses Flask factory pattern for clean architecture.
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
