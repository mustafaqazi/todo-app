#!/usr/bin/env python3

import json

with open('images.json') as f:
    lines = f.readlines()

# Skip warning line and parse JSON
json_content = ''.join(lines[1:])

try:
    data = json.loads(json_content)

    # Find Oracle Linux 9 image (not Cloud Developer, prefer non-aarch64)
    found = None
    for img in data['data']:
        name = img.get('display-name', '')
        if 'Oracle-Linux-9' in name and 'Cloud-Developer' not in name:
            if 'aarch64' not in name:
                print(f"Found (x86_64): {name}")
                print(f"ID: {img['id']}")
                found = True
                break
            elif not found:
                # Keep aarch64 as fallback
                fallback_name = name
                fallback_id = img['id']

    if not found:
        print(f"Found (aarch64 fallback): {fallback_name}")
        print(f"ID: {fallback_id}")

except json.JSONDecodeError as e:
    print(f"Error parsing JSON: {e}")
    # Try finding {..} manually
    start = json_content.find('{')
    end = json_content.rfind('}')
    if start >= 0 and end > start:
        json_content = json_content[start:end+1]
        data = json.loads(json_content)

        for img in data['data']:
            name = img.get('display-name', '')
            if 'Oracle-Linux-9' in name and 'Cloud-Developer' not in name:
                print(f"Found: {name}")
                print(f"ID: {img['id']}")
                break
