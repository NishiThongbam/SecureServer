# src/handlers.py
import os
import html
import uuid
from src.http.request import HTTPRequest
from src.http.response import build_response
from src.config import BASE_DIR, UPLOAD_DIR
from src.utils.logger import logger
from src.database.db import create_user, verify_user, get_user_id, save_file_record, get_user_files
from src.sessions import create_session, get_username_from_session, destroy_session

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
            headers = {"Set-Cookie": f"session_id={session_id}; HttpOnly; Path=/", "Location": "/dashboard"}
            return build_response("Login successful!", 302, "Found", "text/plain", extra_headers=headers)
        else:
            return build_response("Invalid username or password.", 401, "Unauthorized", "text/plain")




def handle_dashboard(request: HTTPRequest) -> bytes:
    session_id = request.cookies.get("session_id")
    username = get_username_from_session(session_id)

    if not username:
        return build_response("", 302, "Found", "text/plain", extra_headers={"Location": "/login"})

    user_id = get_user_id(username)
    files = get_user_files(user_id)

    # Build the HTML rows for the user's uploaded files (escape names to prevent XSS)
    if files:
        rows = ""
        for f in files:
            safe_name = html.escape(f["original_filename"])
            size_kb = round(f["file_size"] / 1024, 2)
            rows += f"<tr><td>{safe_name}</td><td>{size_kb} KB</td><td>{f['uploaded_at']}</td></tr>"
    else:
        rows = "<tr><td colspan='3'>No files uploaded yet.</td></tr>"

    dashboard_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Dashboard - Secure File Share</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px auto; max-width: 700px; }}
        .topbar {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }}
        .card {{ border: 1px solid #ccc; padding: 20px; border-radius: 8px; margin-bottom: 24px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
        th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
        th {{ background: #f4f4f4; }}
        button {{ padding: 8px 16px; background: #2c3e50; color: white; border: none; border-radius: 4px; cursor: pointer; }}
        .logout-btn {{ background: #c0392b; }}
    </style>
</head>
<body>
    <div class="topbar">
        <h2>Welcome, {html.escape(username)}</h2>
        <form action="/logout" method="POST">
            <button class="logout-btn" type="submit">Logout</button>
        </form>
    </div>

    <div class="card">
        <h3>Upload a File</h3>
        <form action="/upload" method="POST" enctype="multipart/form-data">
            <input type="file" name="file" required>
            <button type="submit">Upload</button>
        </form>
    </div>

    <div class="card">
        <h3>Your Uploaded Files</h3>
        <table>
            <tr><th>Filename</th><th>Size</th><th>Uploaded At</th></tr>
            {rows}
        </table>
    </div>
</body>
</html>"""

    return build_response(dashboard_html, 200, "OK", "text/html")


def handle_upload(request: HTTPRequest) -> bytes:
    session_id = request.cookies.get("session_id")
    username = get_username_from_session(session_id)

    if not username:
        return build_response("Unauthorized. Please log in.", 401, "Unauthorized", "text/plain")

    uploaded = request.files.get("file")
    if not uploaded:
        return build_response("No file provided.", 400, "Bad Request", "text/plain")

    # Strip any directory path from the original filename
    original_filename = os.path.basename(uploaded["filename"])
    file_bytes = uploaded["content"]
    file_size = len(file_bytes)

    # Preserve extension if present, but use a random UUID on disk
    _, ext = os.path.splitext(original_filename)
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    save_path = os.path.join(UPLOAD_DIR, stored_filename)

    try:
        with open(save_path, "wb") as f:
            f.write(file_bytes)

        user_id = get_user_id(username)
        save_file_record(user_id, original_filename, stored_filename, file_size)
        logger.info(f"User '{username}' uploaded '{original_filename}' as '{stored_filename}' ({file_size} bytes)")

        return build_response("", 302, "Found", "text/plain", extra_headers={"Location": "/dashboard"})
    except Exception as e:
        logger.error(f"Failed to save file: {e}", exc_info=True)
        return build_response("Internal Server Error while saving file.", 500, "Internal Server Error", "text/plain")


def handle_logout(request: HTTPRequest) -> bytes:
    session_id = request.cookies.get("session_id")
    if session_id:
        destroy_session(session_id)

    headers = {
        "Set-Cookie": "session_id=; HttpOnly; Path=/; Max-Age=0",
        "Location": "/login"
    }
    return build_response("Logged out.", 302, "Found", "text/plain", extra_headers=headers)


def handle_favicon(request: HTTPRequest) -> bytes:
    return build_response("", 204, "No Content", "text/plain")