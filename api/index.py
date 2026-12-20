import os
import sys

# Pastikan root project ada di sys.path agar bisa mengimpor app.py
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
