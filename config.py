import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'vendorbridge-super-secret-key-12345')
    MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/')
    DB_NAME = os.environ.get('DB_NAME', 'vendorbridge')
