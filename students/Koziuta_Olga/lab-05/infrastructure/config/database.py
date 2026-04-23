"""Database configuration"""

DATABASE_URL = "postgresql://user:pass@localhost:5432/booking_db"


def get_db_connection():
    
    print("DB connection would be established here")
    return None