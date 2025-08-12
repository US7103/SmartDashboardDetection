import base64
import requests
import json

image_path = "public/images/person_20250805_124206.jpg"

with open(image_path, "rb") as img_file:
    img_base64 = base64.b64encode(img_file.read()).decode("utf-8")

response = requests.post(
    "http://localhost:11434/api/generate",
    json={
        "model": "llava",
        "prompt": "Describe the image briefly",
        "images": [img_base64]
    },
    timeout=20
)

print("Status Code:", response.status_code)

# Print full raw text
print("Raw response text:\n", response.text)

# Parse and extract description
for line in response.text.strip().split("\n"):
    try:
        data = json.loads(line)
        if "response" in data:
            print("✅ Image Description:", data["response"])
    except json.JSONDecodeError:
        continue
