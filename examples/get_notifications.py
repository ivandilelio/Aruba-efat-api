"""Fetch notifications associated with an invoice."""

from __future__ import annotations

import os

from aruba_efat import (
    ArubaClient,
    Environment,
    InvoiceDirection,
    NotificationFindBy,
)


def main() -> None:
    with ArubaClient(env=Environment.DEMO) as client:
        client.sign_in(
            username=os.environ["ARUBA_USERNAME"],
            password=os.environ["ARUBA_PASSWORD"],
        )

        notifications = client.get_invoice_notifications(
            direction=InvoiceDirection.SENT,
            find_by=NotificationFindBy.INVOICE_FILENAME,
            value="IT00000000000_00001.xml",
        )
        print(notifications.data)


if __name__ == "__main__":
    main()
