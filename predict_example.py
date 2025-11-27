#!/usr/bin/env python3
"""Simple example client to call the prediction API with an API key."""
import argparse
import os
import json
try:
    import requests
except Exception:
    raise SystemExit('This script requires the `requests` package. Install with: pip install requests')


def main():
    p = argparse.ArgumentParser(description='Call the /predict endpoint with JSON and API key')
    p.add_argument('--url', default=os.environ.get('API_URL', 'http://127.0.0.1:8000/predict'))
    p.add_argument('--key', default=os.environ.get('API_KEY'))
    p.add_argument('--air_ppm', type=float, required=True)
    p.add_argument('--temperature', type=float, default=25.0)
    p.add_argument('--humidity', type=float, default=60.0)
    p.add_argument('--time_since_flush', type=float, default=0.0)
    p.add_argument('--uses_since_flush', type=int, default=0)
    p.add_argument('--ventilation_on', type=int, default=0)
    p.add_argument('--usage_intensity', type=float, default=0.5)
    p.add_argument('--status_code', type=int, default=0)
    args = p.parse_args()

    headers = {'Content-Type': 'application/json'}
    if args.key:
        headers['x-api-key'] = args.key

    data = {
        'data': {
            'air_ppm': args.air_ppm,
            'temperature': args.temperature,
            'humidity': args.humidity,
            'time_since_flush': args.time_since_flush,
            'uses_since_flush': args.uses_since_flush,
            'ventilation_on': args.ventilation_on,
            'usage_intensity': args.usage_intensity,
            'status_code': args.status_code
        }
    }

    try:
        resp = requests.post(args.url, headers=headers, data=json.dumps(data), timeout=10)
        print('Status:', resp.status_code)
        try:
            print('JSON response:', resp.json())
        except Exception:
            print('Response text:', resp.text)
    except Exception as e:
        print('Request failed:', e)


if __name__ == '__main__':
    main()
