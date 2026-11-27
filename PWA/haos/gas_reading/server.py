"""Small LAN server. Run behind HTTPS for installable iOS home-screen use."""
import json
import os
import secrets
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from gas_company import SubmissionUncertain, load_account, submit, validate_reading

ROOT = Path(__file__).resolve().parent / 'static'
TOKEN = secrets.token_urlsafe(32)
LOCK = threading.Lock()
def load_credentials(path=None):
    """Read YAML as strings to preserve leading zeros; file overrides environment."""
    path = path or Path(__file__).resolve().parent / 'secrets.yaml'
    try:
        with open(path, encoding='utf-8') as source:
            values = yaml.load(source, Loader=yaml.BaseLoader) or {}
    except FileNotFoundError:
        values = {}
    if not isinstance(values, dict):
        raise ValueError('secrets.yaml must contain a mapping of credential keys')
    keys = ('gas_user_id', 'gas_phone_zone', 'gas_phone_number')
    credentials = []
    for key in keys:
        value = values.get(key, os.environ.get(key.upper(), ''))
        if not isinstance(value, str):
            raise ValueError(f'{key} must be a scalar value')
        credentials.append(value.strip())
    return tuple(credentials)


CREDENTIALS = load_credentials()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; connect-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; base-uri 'none'; frame-ancestors 'none'")
        super().end_headers()

    def json_response(self, status, body):
        data = json.dumps(body).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if urlsplit(self.path).path == '/api/session':
            return self.json_response(200, {'token': TOKEN})
        if urlsplit(self.path).path == '/api/account':
            if not all(CREDENTIALS):
                return self.json_response(503, {'error': '伺服器尚未設定帳號資料。'})
            try:
                return self.json_response(200, load_account(*CREDENTIALS))
            except Exception:
                return self.json_response(502, {'error': '無法載入天然氣公司資料，請稍後再試。'})
        return super().do_GET()

    def do_POST(self):
        if self.path != '/api/submit':
            return self.json_response(404, {'error': 'Not found.'})
        if not secrets.compare_digest(self.headers.get('X-Submission-Token', ''), TOKEN):
            return self.json_response(403, {'error': 'Session expired. Reload the app.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length < 1 or length > 1024 or self.headers.get_content_type() != 'application/json':
                raise ValueError()
            reading = validate_reading(json.loads(self.rfile.read(length)).get('reading'))
        except (ValueError, TypeError, AttributeError):
            return self.json_response(400, {'error': 'Enter one to four digits.'})
        if not all(CREDENTIALS):
            return self.json_response(503, {'error': 'Server credentials are not configured.'})
        if not LOCK.acquire(blocking=False):
            return self.json_response(409, {'error': 'Another submission is in progress.'})
        try:
            result = submit(reading, *CREDENTIALS)
            result['reading'] = reading
            return self.json_response(200, result)
        except SubmissionUncertain:
            return self.json_response(502, {'uncertain': True, 'error': 'The submission may have reached the gas company, but its response could not be verified. Check with the company before retrying.'})
        except Exception:
            return self.json_response(502, {'error': 'Could not reach or log in to the gas company. No reading was submitted.'})
        finally:
            LOCK.release()


if __name__ == '__main__':
    host = os.environ.get('HOST', '127.0.0.1')
    port = int(os.environ.get('PORT', '8080'))
    ThreadingHTTPServer((host, port), Handler).serve_forever()
