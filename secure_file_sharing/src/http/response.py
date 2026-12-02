

def build_response(
        body: str, 
        status_code: int = 200, 
        status_text: str = "OK",
        content_type: str = "text/html",
        extra_headers: dict=None # type: ignore
        ) -> bytes:
    response_line = f"HTTP/1.1 {status_code} {status_text}\r\n"

    content_type_header = f"Content-Type: {content_type}\r\n"

    body_bytes = body.encode('utf-8')
    
    content_length = f"Content-Length: {len(body_bytes)}\r\n"
    # Tell the browser not to keep the socket open after receiving the page
    connection_header = "Connection: close\r\n"

    headers = (
        response_line
        + f"Content-Type: {content_type}\r\n"
        + f"Content-Length: {len(body_bytes)}\r\n"
        + "Connection: close\r\n"
    )


    if extra_headers:
        for key, value in extra_headers.items():
            headers+=f"{key}: {value}\r\n"

    headers += "\r\n"

    return headers.encode('utf-8') + body_bytes