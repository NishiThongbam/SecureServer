# src/server.py
import socket
from src.config import HOST, PORT, MAX_CONNECTIONS, MAX_UPLOAD_SIZE
from src.utils.logger import logger

# Import our new HTTP classes!
from src.http.request import HTTPRequest
from src.http.router import Router
from src.handlers import  handle_dashboard,handle_logout,handle_upload,handle_home,handle_login,handle_secret,handle_upload_stub, handle_about, handle_register, handle_favicon


def start_server():


    router=Router()
    router.add_route("GET","/", handle_home)
    router.add_route("GET", "/secret", handle_secret)
    router.add_route("POST","/upload", handle_upload_stub)
    router.add_route("GET","/about", handle_about)
    router.add_route("GET","/register", handle_register)
    router.add_route("POST","/register", handle_register)
    router.add_route("GET", "/login", handle_login)
    router.add_route("POST", "/login", handle_login)
    router.add_route("GET", "/favicon.ico", handle_favicon)
    router.add_route("GET", "/dashboard", handle_dashboard)
    router.add_route("POST", "/upload", handle_upload)   # Replaces handle_upload_stub
    router.add_route("POST", "/logout", handle_logout)





    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    server_socket.bind((HOST, PORT))
    server_socket.listen(MAX_CONNECTIONS)
    server_socket.settimeout(1.0)
    logger.info(f"Server is now listening on {HOST}:{PORT}")

    try:
        logger.info("Waiting for a client to connect...")

        while True:
            try:
                client_socket, client_address = server_socket.accept()
                
            except socket.timeout:
                continue

            logger.info(f"Connection established with {client_address}")
            client_socket.settimeout(2.0)

            try:
                # 5a. Receive data
                data = receive_full_request(client_socket)
                if not data:
                    continue # If browser sent nothing, skip to the next loop

                # Parse the raw bytes into our HTTPRequest object
                request = HTTPRequest(data)

                response_bytes = router.handle_request(request)

                # 5b. Send the properly formatted HTTP response back
                client_socket.sendall(response_bytes)

            except Exception as e:
                logger.error(f"Error handling client: {e}", exc_info=True)
            finally:
                # 6. Close the client connection
                client_socket.close()
                logger.info("Client connection closed.")


    except socket.timeout:
            # Normal when a browser opens an idle pre-connection and sends nothing
            logger.debug(f"Client {client_address} timed out (no data sent).")
    except KeyboardInterrupt:
        logger.info("Server manually stopped.")
    
    except Exception as e:
        logger.error(f"Error handling client: {e}", exc_info=True)
    finally:
        # Shut down the main server socket
        server_socket.close()
        logger.info("Server socket closed.")

def receive_full_request(client_socket) -> bytes:
    """Reads the full HTTP headers and body using Content-Length."""
    buffer = b""

    while b"\r\n\r\n" not in buffer:
        chunk = client_socket.recv(4096)
        if not chunk:
            return buffer
        buffer += chunk
        if len(buffer) > 16384:
            break

    if b"\r\n\r\n" not in buffer:
        return buffer

    header_bytes, body_bytes = buffer.split(b"\r\n\r\n", 1)
    header_text = header_bytes.decode("utf-8", errors="replace")

    content_length = 0
    for line in header_text.split("\r\n")[1:]:
        if line.strip().lower().startswith("content-length:"):
            try:
                content_length = int(line.split(":", 1)[1].strip())
            except ValueError:
                content_length = 0
            break

    if content_length > MAX_UPLOAD_SIZE:
        raise ValueError("Payload too large")

    while len(body_bytes) < content_length:
        remaining = content_length - len(body_bytes)
        chunk = client_socket.recv(min(4096, remaining))
        if not chunk:
            break
        body_bytes += chunk

    # MUST return header_bytes + separator + body_bytes (NOT buffer)
    return header_bytes + b"\r\n\r\n" + body_bytes