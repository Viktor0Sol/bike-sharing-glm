"""Descarga y descomprime el Bike Sharing Dataset (UCI) de forma reproducible.

Uso (desde la raíz del proyecto):
    python data/get_data.py           # descarga solo si falta algo
    python data/get_data.py --force   # vuelve a descargar y extraer

Estructura resultante:
    data/
    ├── raw/bike_sharing.zip   # archivo original descargado
    ├── day.csv
    ├── hour.csv
    └── Readme.txt
"""

import argparse
import hashlib
import ssl
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip"

# SHA-256 esperado del zip: si UCI cambia el archivo, el script falla en vez de
# usar datos distintos sin avisar. (Pon None para desactivar la verificación.)
EXPECTED_SHA256 = "b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401"

DATA_DIR = Path(__file__).resolve().parent
RAW_DIR = DATA_DIR / "raw"
ZIP_PATH = RAW_DIR / "bike_sharing.zip"
EXPECTED_FILES = ["day.csv", "hour.csv", "Readme.txt"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ssl_context() -> ssl.SSLContext:
    """Usa los certificados de `certifi` si está instalado (más actualizados que
    los del sistema, que en Windows a veces fallan con 'certificate has expired')."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    print(f"Descargando {url} ...")
    try:
        resp = urllib.request.urlopen(url, timeout=60, context=ssl_context())
    except urllib.error.URLError as e:
        if isinstance(e.reason, ssl.SSLCertVerificationError):
            sys.exit(f"ERROR de certificado SSL: {e.reason}\n"
                     "Solución: pip install certifi  (y vuelve a ejecutar el script)")
        raise
    with resp, open(tmp, "wb") as f:
        while chunk := resp.read(1 << 20):
            f.write(chunk)
    tmp.replace(dest)  # solo se renombra si la descarga terminó bien
    print(f"Guardado en {dest}")


def verify(path: Path) -> None:
    digest = sha256(path)
    if EXPECTED_SHA256 is None:
        print(f"SHA-256: {digest}  (cópialo en EXPECTED_SHA256 para fijarlo)")
    elif digest != EXPECTED_SHA256:
        sys.exit(f"ERROR: el hash no coincide.\n  esperado: {EXPECTED_SHA256}\n  obtenido: {digest}")
    else:
        print("Hash verificado correctamente.")


def extract(zip_path: Path, dest: Path) -> None:
    with zipfile.ZipFile(zip_path) as zf:
        for name in EXPECTED_FILES:
            zf.extract(name, dest)
    print(f"Extraídos {', '.join(EXPECTED_FILES)} en {dest}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="re-descargar y re-extraer")
    args = parser.parse_args()

    if not args.force and all((DATA_DIR / f).exists() for f in EXPECTED_FILES):
        print("Los datos ya existen. Usa --force para volver a descargarlos.")
        return

    if args.force or not ZIP_PATH.exists():
        download(URL, ZIP_PATH)
    verify(ZIP_PATH)
    extract(ZIP_PATH, DATA_DIR)


if __name__ == "__main__":
    main()
