"""Start the standalone server with HA Supervisor's private app options."""
import json
from http.server import ThreadingHTTPServer
from pathlib import Path

import server


def credentials_from_options(path=Path('/data/options.json')):
    with path.open(encoding='utf-8') as source:
        options = json.load(source)
    keys = ('gas_user_id', 'gas_phone_zone', 'gas_phone_number')
    values = tuple(options.get(key, '') for key in keys)
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError('Configure all three gas credentials in the app settings.')
    return tuple(value.strip() for value in values)


if __name__ == '__main__':
    server.CREDENTIALS = credentials_from_options()
    print('Starting Home Gas Reading on port 8080', flush=True)
    ThreadingHTTPServer(('0.0.0.0', 8080), server.Handler).serve_forever()
