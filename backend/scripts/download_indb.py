import os
import urllib.request

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "indb_raw")
os.makedirs(RAW_DIR, exist_ok=True)

FILES = [
    "INDB.xlsx",
    "recipes.xlsx",
    "recipes_names.xlsx",
    "recipes_servingsize.xlsx",
    "USDA_nrf.xlsx",
    "Units.xlsx",
    "UK_fct.xlsx",
    "US_fct.xlsx",
    "recipe_links.xlsx",
    "INDB.do",
    "README.md"
]

BASE_URL = "https://raw.githubusercontent.com/lindsayjaacks/Indian-Nutrient-Databank-INDB-/main/"

def download_all():
    for f in FILES:
        url = BASE_URL + f
        dest = os.path.join(RAW_DIR, f)
        print(f"Downloading {f}...")
        urllib.request.urlretrieve(url, dest)
        size = os.path.getsize(dest)
        print(f"  Saved to {dest} ({size} bytes)")

if __name__ == "__main__":
    download_all()

