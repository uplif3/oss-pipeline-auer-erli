#!/usr/bin/env python3
"""
AI Code Review — CI/CD Pipeline Step (using Google Gemini API)
Sendet den aktuellen Git-Diff an Gemini und gibt Security-Feedback aus.
"""
import json
import os
import subprocess
import urllib.request
import urllib.error
import sys

API_KEY = os.environ.get("GEMINI_API_KEY", "")

if not API_KEY:
    print("⚠️  No GEMINI_API_KEY set — skipping AI review")
    sys.exit(0)

# Get git diff
try:
    diff = subprocess.check_output(
        ["git", "diff", "HEAD~1", "HEAD"], stderr=subprocess.DEVNULL
    ).decode("utf-8")
except subprocess.CalledProcessError:
    diff = subprocess.check_output(
        ["git", "show", "HEAD"], stderr=subprocess.DEVNULL
    ).decode("utf-8")

if not diff.strip():
    print("No diff found — skipping AI review")
    sys.exit(0)

diff_preview = diff[:4000] + ("\n... [truncated]" if len(diff) > 4000 else "")

prompt = f"""You are a security-focused code reviewer in a CI/CD pipeline.
Review the following git diff. Focus on:
1. Security issues (SQL injection, hardcoded secrets, insecure patterns)
2. Bugs or obvious logic errors
3. Violated best practices

Be concise. Format your response as a short bullet list.
If you find a SQL injection vulnerability, be explicit about it.

```diff
{diff_preview}
```"""

url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"

payload = {
    "contents": [{"parts": [{"text": prompt}]}]
}

req = urllib.request.Request(
    url,
    data=json.dumps(payload).encode(),
    headers={"content-type": "application/json"},
)

print("=== Gemini AI Code Review ===")
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read())
        review = result["candidates"][0]["content"]["parts"][0]["text"]
        print(review)
except urllib.error.HTTPError as e:
    print(f"API error {e.code}: {e.read().decode()}")
    sys.exit(1)
print("=============================")
