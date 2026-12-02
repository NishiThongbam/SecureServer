# src/handlers.py
import os
from src.http.request import HTTPRequest
from src.http.response import build_response
from src.config import BASE_DIR
from src.utils.logger import logger
from src.database.db import create_user, verify_user
from src.sessions import create_session, get_username_from_session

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


def handle_secret(request: HTTPRequest) -> bytes:
    session_id = request.cookies.get("session_id")
    username = get_username_from_session(session_id) # type: ignore

    if not username:
        return build_response(
            "Unauthorized. Please <a href='/login'>log in</a> first.",
            401,
            "Unauthorized",
            "text/html"
        )
    return build_response(f"<h1>Welcome back, {username}!</h1><p>You accessed a protected route.</p>", 200, "OK", "text/html")



def handle_login(request: HTTPRequest) -> bytes: # type: ignore
    if request.method == "GET":
        return serve_html_file("login.html")

    elif request.method == "POST":
        username = request.form_data.get("username")
        password = request.form_data.get("password")

        if not username or not password:
            return build_response("Missing username or password.", 400, "Bad Request", "text/plain")

        if verify_user(username, password):
            session_id = create_session(username)
            cookie_header = {"Set-Cookie": f"session_id={session_id}; HttpOnly; Path=/", "Location": "/secret"}
            return build_response("Login successful!", 302, "Found", "text/plain", extra_headers=cookie_header)
        else:
            return build_response("Invalid username or password.", 401, "Unauthorized", "text/plain")


def handle_favicon(request: HTTPRequest) -> bytes:
    return build_response("", 204, "No Content", "text/plain")