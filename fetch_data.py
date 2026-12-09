"""Download the public dataset used by this project.

Dataset: City of Austin - Program Budget Operating Budget vs Expense (raw data), 57,996 rows.
Source : https://datahub.austintexas.gov/resource/g5k8-8sud (Socrata dataset id g5k8-8sud)
Licence: City of Austin open data portal; published for public use.
"""
import hashlib
import pathlib
import urllib.request

URL = "https://datahub.austintexas.gov/resource/g5k8-8sud.csv?$limit=500000"
DEST = pathlib.Path(__file__).resolve().parent / "data" / "austin_budget_vs_expense.csv"


def main():
    DEST.parent.mkdir(parents=True, exist_ok=True)
    if not DEST.exists():
        print("downloading", URL)
        urllib.request.urlretrieve(URL, DEST)
    raw = DEST.read_bytes()
    print("file  :", DEST)
    print("bytes :", len(raw))
    print("sha256:", hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
