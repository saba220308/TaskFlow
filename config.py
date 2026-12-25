
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = 'taskflow-secret-key-2026'
    DATABASE = os.path.join(BASE_DIR, 'taskflow.db')

