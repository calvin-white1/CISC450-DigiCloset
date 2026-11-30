import psycopg
import os
from dotenv import load_dotenv

def get_connection():
    return psycopg.connect(url)

load_dotenv()                         
url = os.getenv("DATABASE_URL")        