import os
import tarfile
import urllib.request

DEST_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "ifct2017")
os.makedirs(DEST_DIR, exist_ok=True)
tgz_path = os.path.join(DEST_DIR, "ifct2017.tgz")

url = "https://registry.npmjs.org/ifct2017/-/ifct2017-2.1.2.tgz"
print(f"Downloading IFCT 2017 package from {url}...")
urllib.request.urlretrieve(url, tgz_path)
print(f"Downloaded ({os.path.getsize(tgz_path)} bytes). Extracting...")

with tarfile.open(tgz_path, "r:gz") as tar:
    tar.extractall(DEST_DIR)

print("Extraction complete. Extracted contents:")
for root, dirs, files in os.walk(DEST_DIR):
    for f in files:
        if f.endswith(('.csv', '.json', '.js', '.md')):
            p = os.path.join(root, f)
            print(f"  {os.path.relpath(p, DEST_DIR)} ({os.path.getsize(p)} bytes)")

