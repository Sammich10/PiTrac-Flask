#!/usr/bin/env python3

from app import create_app
import sys
import os
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

if __name__ == '__main__':

    config_path = os.path.join(BASE_DIR, 'app', 'config', 'app.json')
    with open(config_path, 'r') as f:
        config = json.load(f)

    app = create_app(config)
    # For HTTPS, use ssl_context='adhoc' (requires pyopenssl)
    # app.run(host='0.0.0.0', port=5000, debug=True, ssl_context='adhoc')
    
    # Extract Flask configuration from the loaded config
    host = config['Network']['Flask']['Hostname']
    port = config['Network']['Flask']['Port']
    debug = config['Network']['Flask']['Debug']

    # Replace missing values with defaults if necessary
    if not host:
        print("Hostname not specified, using default '0.0.0.0'")
        host = '0.0.0.0'
    if not port:
        print("Port not specified, using default 5000")
        port = 5000
    if debug is None:
        print("Debug not specified, using default True")
        debug = True

    # For HTTP only
    app.run(host=host, port=port, debug=debug)