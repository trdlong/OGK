# TLS Certificates (Generated Locally)

Run `setup.bat` or `python tools/generate_tls.py` to create an offline Lab Root CA (`ca.crt`), server certificate (`server.crt`, `server.key`) with SANs (`localhost`, `127.0.0.1`, `::1`, LAN IP), and SPKI SHA-256 pin (`spki_pin.txt`). Private keys are never committed to version control.
