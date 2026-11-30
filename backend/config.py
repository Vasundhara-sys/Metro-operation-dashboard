import os


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'metro-anomaly-secret-key-2024')
    SQLALCHEMY_DATABASE_URI = 'sqlite:///metro_anomaly.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_EXPIRATION_HOURS = 24
