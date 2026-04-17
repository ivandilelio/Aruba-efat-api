"""Search invoices by filename."""

from __future__ import annotations

import os

from aruba_efat import ArubaClient, Environment, InvoiceDirection, SearchFindBy


def main() -> None:
    with ArubaClient(env=Environment.DEMO) as client:
        client.sign_in(
            username=os.environ["ARUBA_USERNAME"],
            password=os.environ["ARUBA_PASSWORD"],
        )

        sent = client.search_invoice(
            direction=InvoiceDirection.SENT,
            find_by=SearchFindBy.USERNAME,
            value=client.username,
        )
        print(f"Sent invoices ({sent.status_code}): {sent.data}")

        received = client.search_invoice(
            direction=InvoiceDirection.RECEIVED,
            find_by=SearchFindBy.FILENAME,
            value="IT00000000000_00001.xml",
        )
        print(f"Received invoice: {received.data}")


if __name__ == "__main__":
    main()
