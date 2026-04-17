# aruba-efat-api

Client Python non ufficiale per le API REST di
[Aruba Fatturazione Elettronica](https://fatturazioneelettronica.aruba.it/apidoc/docs.html).

Permette di autenticarsi (OAuth2 password grant / JWT), inviare fatture
elettroniche allo SdI tramite Aruba, cercare fatture emesse o ricevute e
scaricare le notifiche.

## Installazione

```bash
pip install aruba-efat-api
```

In alternativa, dalla sorgente:

```bash
git clone https://github.com/ivandilelio/aruba-efat-api
cd aruba-efat-api
pip install -e .[dev]
```

## Ambienti

| Ambiente | Auth URL | API URL |
|----------|----------|---------|
| `demo`   | `https://demoauth.fatturazioneelettronica.aruba.it` | `https://demows.fatturazioneelettronica.aruba.it` |
| `prod`   | `https://auth.fatturazioneelettronica.aruba.it`     | `https://ws.fatturazioneelettronica.aruba.it`     |

Le URL possono essere sovrascritte con le variabili d'ambiente
`ARUBA_AUTH_URL` / `ARUBA_API_URL` oppure con i parametri `auth_url` /
`api_url` del costruttore.

## Quickstart

```python
from aruba_efat import ArubaClient, Environment

with ArubaClient(env=Environment.DEMO) as client:
    client.sign_in(username="demo_user", password="demo_password")

    # Invio di una fattura non firmata (Aruba firma per conto nostro)
    result = client.upload_invoice(xml_path="fattura.xml")
    print(result.data["uploadFileName"])

    # Invio di una fattura già firmata (.p7m, base64)
    result = client.upload_invoice(data_file="MIIK...", signed=True)
```

### Rinfresco del token

```python
client.refresh_token()  # usa il refresh_token memorizzato da sign_in()
```

### Ricerca fatture

```python
from aruba_efat import InvoiceDirection, SearchFindBy

client.search_invoice(
    direction=InvoiceDirection.SENT,
    find_by=SearchFindBy.USERNAME,
    value="mio_username",
)

client.search_invoice(
    direction="received",
    find_by="filename",
    value="IT00000000000_00001.xml",
)
```

### Notifiche

```python
from aruba_efat import InvoiceDirection, NotificationFindBy

client.get_invoice_notifications(
    direction=InvoiceDirection.SENT,
    find_by=NotificationFindBy.INVOICE_FILENAME,
    value="IT00000000000_00001.xml",
)
```

## Endpoint coperti

| Operazione | Metodo | Path |
|-----------|--------|------|
| `sign_in`                    | `POST` | `/auth/signin` (grant_type=password) |
| `refresh_token`              | `POST` | `/auth/signin` (grant_type=refresh_token) |
| `upload_invoice(signed=False)` | `POST` | `/services/invoice/upload` |
| `upload_invoice(signed=True)`  | `POST` | `/services/invoice/uploadSigned` |
| `search_invoice` sent/username  | `GET` | `/services/invoice/out/findByUsername` |
| `search_invoice` sent/filename  | `GET` | `/services/invoice/out/getByFilename` |
| `search_invoice` sent/id        | `GET` | `/services/invoice/out/{id}` |
| `search_invoice` received/*     | `GET` | `/services/invoice/in/...` |
| `get_invoice_notifications`     | `GET` | `/services/notification/{out,in}/{getByFilename,getByInvoiceFilename,{id}}` |

## Gestione degli errori

Tutte le eccezioni derivano da `ArubaError`:

- `ArubaValidationError` – argomenti non validi lato client.
- `ArubaAuthError` – credenziali non valide o refresh scaduto.
- `ArubaUploadError` – upload rifiutato da Aruba (`errorCode != "0000"`).
- `ArubaNotAuthenticatedError` – chiamata API senza aver fatto `sign_in()`.
- `ArubaAPIError` – errore HTTP generico.

## Test

```bash
pip install -e .[dev]
pytest
```

I test usano [`responses`](https://github.com/getsentry/responses) per
mockare l'HTTP e non richiedono credenziali Aruba.

## Licenza

GPL-3.0-or-later. Vedere il file [LICENSE](LICENSE).

## Disclaimer

Questa libreria non è prodotta né supportata da Aruba S.p.A. Consultare la
[documentazione ufficiale](https://fatturazioneelettronica.aruba.it/apidoc/docs.html)
per il contratto d'uso e la descrizione dettagliata delle API.
