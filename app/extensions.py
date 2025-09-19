"""
Extensions: MongoDB, JWT, and other Flask extensions.
"""
from flask_pymongo import PyMongo
from flask_jwt_extended import JWTManager

# Initialize extensions
mongo = PyMongo()
jwt = JWTManager() 