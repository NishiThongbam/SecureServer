# src/http/request.py
import re
import urllib.parse
from src.utils.logger import logger

class HTTPRequest:
    def __init__(self, raw_data: bytes):
        self.method = ""
        self.path = ""
        self.version = ""
        self.headers = {}
        self.cookies = {}
        self.form_data = {}
        self.files = {}
        self.body = b""

        self._parse(raw_data)

    def _parse(self, raw_data: bytes):
        # Split headers and body in raw bytes so binary uploads stay intact
        parts = raw_data.split(b"\r\n\r\n", 1)
        headers_text = parts[0].decode("utf-8", errors="replace")
        self.body = parts[1] if len(parts) > 1 else b""

        lines = headers_text.split("\r\n")
        if not lines or not lines[0]:
            return

        # 1. Request Line
        request_line = lines[0].split(" ")
        if len(request_line) == 3:
            self.method, self.path, self.version = request_line

        # 2. Headers
        for line in lines[1:]:
            if ":" in line:
                key, value = line.split(":", 1)
                self.headers[key.strip().lower()] = value.strip()

        # 3. Cookies
        cookie_header = self.headers.get("cookie", "")
        if cookie_header:
            for pair in cookie_header.split(";"):
                if "=" in pair:
                    k, v = pair.strip().split("=", 1)
                    self.cookies[k] = v

        # 4. POST Body (standard form or multipart file upload)
        if self.method == "POST" and self.body:
            content_type = self.headers.get("content-type", "")
            if "multipart/form-data" in content_type:
                self._parse_multipart(content_type)
            else:
                body_text = self.body.decode("utf-8", errors="replace")
                parsed_body = urllib.parse.parse_qs(body_text)
                self.form_data = {k: v[0] for k, v in parsed_body.items()}
                logger.debug(f"Parsed Form Data: {self.form_data}")

    def _parse_multipart(self, content_type: str):
        """Extracts files and text fields from a multipart/form-data body."""
        if "boundary=" not in content_type:
            return

        boundary = content_type.split("boundary=", 1)[1].strip().strip('"')
        delimiter = ("--" + boundary).encode("utf-8")

        for part in self.body.split(delimiter)[1:]:
            if part.startswith(b"--") or not part.strip():
                continue

            if part.startswith(b"\r\n"):
                part = part[2:]
            if part.endswith(b"\r\n"):
                part = part[:-2]
            if b"\r\n\r\n" not in part:
                continue

            part_headers_bytes, part_content = part.split(b"\r\n\r\n", 1)
            part_headers = part_headers_bytes.decode("utf-8", errors="replace")

            name_match = re.search(r'name="([^"]+)"', part_headers)
            file_match = re.search(r'filename="([^"]*)"', part_headers)

            if not name_match:
                continue

            field_name = name_match.group(1)
            if file_match and file_match.group(1):
                self.files[field_name] = {
                    "filename": file_match.group(1),
                    "content": part_content
                }
                logger.debug(f"Parsed File Upload: {file_match.group(1)} ({len(part_content)} bytes)")
            else:
                self.form_data[field_name] = part_content.decode("utf-8", errors="replace")