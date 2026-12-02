import sqlite3
import bcrypt

from src.config import DB_FILE
from src.utils.logger import logger




    


def get_connection():
    #check_same_thread is needed because we might handle request on different threads later
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)

    conn.row_factory=sqlite3.Row
    return conn



def init_db():
    logger.info("Initializing databse schema...")
    conn=get_connection()
    cursor= conn.cursor()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )            
""")

        # 2. Create the Files table (with a Foreign Key linking to users)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                internal_filename TEXT UNIQUE NOT NULL,
                owner_id INTEGER NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (owner_id) REFERENCES users (id)
            )
        """)

        conn.commit()
        logger.info("Database table created successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}", exc_info=True)
    finally:
        conn.close()




def create_user(username:str, plain_text_password:str)-> bool:

    conn=get_connection()
    cursor=conn.cursor()

    try:

       # 1. Generate a salt and hash the password
       # bcrypt requires bytes, so we encode the password first
        salt=bcrypt.gensalt()
        hashed_password_bytes=bcrypt.hashpw(plain_text_password.encode('utf-8'),salt)

        hashed_password_str= hashed_password_bytes.decode('utf-8')

        #Insert into database
        cursor.execute(
            "INSERT INTO users (username, password_hash) VALUES (?,?)",
            (username,hashed_password_str)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        #TRiggers if username not unique
        return False
    except Exception as e:
        logger.error(f"Error creating user: {e}", exc_info=True)
        return False
    finally:
        conn.close()


def verify_user(username: str, plain_text_password:str)->bool:
    """Checks if username exists and password matches"""
    conn=get_connection()
    cursor=conn.cursor()

    try:
        cursor.execute("SELECT password_hash FROM users WHERE username = ?", (username,))
        row=cursor.fetchone()
        if not row:
            return False

        stored_hash =row["password_hash"].encode("utf-8")
        return bcrypt.checkpw(plain_text_password.encode("utf-8"),stored_hash)
    except Exception as e:
        logger.error(f"ERror verifying user: {e}",exc_info=True)
        return False
    finally:
        conn.close()