import psycopg

from os.path import isfile
from src.config import config

DATABASE_URL = config["DATABASE_URL"]