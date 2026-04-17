"""Upload an invoice XML to Aruba (demo environment).

Usage:
    ARUBA_USERNAME=... ARUBA_PASSWORD=... python examples/upload_invoice.py path/to/fattura.xml
"""

from __future__ import annotations

import os
import sys

from aruba_efat import ArubaClient, Environment
from aruba_efat.exceptions import ArubaError


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2

    xml_path = sys.argv[1]
    username = os.environ["ARUBA_USERNAME"]
    password = os.environ["ARUBA_PASSWORD"]

    with ArubaClient(env=Environment.DEMO) as client:
        try:
            client.sign_in(username=username, password=password)
            result = client.upload_invoice(xml_path=xml_path)
        except ArubaError as exc:
            print(f"Error: {exc}")
            return 1

    print("Upload OK:", result.data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
