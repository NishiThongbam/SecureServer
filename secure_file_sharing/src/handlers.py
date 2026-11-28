# src/handlers.py
import os
from src.http.request import HTTPRequest
from src.http.response import build_response
from src.config import BASE_DIR
from src.utils.logger import logger
from src.database.db import create_user

def serve_html_file(filename: str) -> bytes:
    """Reads an HTML file from the public folder and returns an HTTP response."""
    filepath = os.path.join(BASE_DIR, 'public', filename)
    try:
        with open(filepath, 'r', encoding='utf-8') as file:
            html_content = file.read()
        return build_response(html_content, 200, "OK")
                              
    except FileNotFoundError:
        logger.error(f"File not found: {filepath}")
        return build_response("<h1>404 - File Not Found</h1>", 404, "Not Found")

def handle_home(request: HTTPRequest) -> bytes:
    return serve_html_file('index.html')

def handle_secret(request: HTTPRequest) -> bytes:
    return build_response("You found the secret area.", 200, "OK")

def handle_upload_stub(request: HTTPRequest) -> bytes:
    if request.method == "POST":
        return build_response("File uploaded successfully!", 200, "OK")
    return build_response("Please POST a file.", 400, "Bad Request")

def handle_about(request: HTTPRequest) -> bytes:
    return build_response("About this MCA Mini Project", 200, "OK")

def handle_register(request: HTTPRequest) -> bytes: # type: ignore
    if request.method == "GET":
        return serve_html_file('register.html')
        
    elif request.method == "POST":
        username = request.form_data.get("username")
        password = request.form_data.get("password")
        
        if not username or not password:
            return build_response("Missing username or password.", 400, "Bad Request")
            
        success = create_user(username, password)
        if success:
            return build_response(f"Success! User '{username}' registered.", 200, "OK")
        else:
            return build_response("Username already taken. Please try another.", 409, "Conflict")