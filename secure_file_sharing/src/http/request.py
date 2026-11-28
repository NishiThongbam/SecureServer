# src/http/request.py
import urllib.parse
from src.utils.logger import logger

class HTTPRequest:
    def __init__(self, raw_data: bytes):
        self.method = ""
        self.path = ""
        self.version = ""
        self.headers = {}
        self.form_data = {}  # Holds parsed POST form fields
        
        request_text = raw_data.decode('utf-8', errors='replace')
        self._parse(request_text)

    def _parse(self, request_text: str):
        parts = request_text.split('\r\n\r\n', 1)
        headers_part = parts[0]
        body_part = parts[1] if len(parts) > 1 else ""

        lines = headers_part.split('\r\n')
        if not lines or not lines[0]:
            return

        # 1. Request Line
        request_line = lines[0].split(' ')
        if len(request_line) == 3:
            self.method, self.path, self.version = request_line

        # 2. Headers
        for line in lines[1:]:
            if ':' in line:
                key, value = line.split(':', 1)
                self.headers[key.strip().lower()] = value.strip()

        # 3. POST Form Body
        if self.method == "POST" and body_part:
            parsed_body = urllib.parse.parse_qs(body_part)
            self.form_data = {k: v[0] for k, v in parsed_body.items()}
            logger.debug(f"Parsed Form Data: {self.form_data}")