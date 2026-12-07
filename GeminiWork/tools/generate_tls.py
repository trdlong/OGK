"""Generate offline Lab Root CA, TLS 1.2+ server certificate with LAN/loopback SANs, and SPKI SHA-256 pin."""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import ipaddress
import socket
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

ROOT = Path(__file__).resolve().parents[1]
CERT_DIR = ROOT / "certs"


def _detect_lan_ips() -> list[str]:
    ips: set[str] = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127.") and not ip.startswith("169.254."):
                ips.add(ip)
    except OSError:
        pass
    return sorted(ips)


def _spki_pin(cert: x509.Certificate) -> str:
    der = cert.public_key().public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return "sha256/" + base64.b64encode(hashlib.sha256(der).digest()).decode("ascii")


def generate_certs(force: bool = False) -> tuple[Path, Path, Path, str]:
    CERT_DIR.mkdir(parents=True, exist_ok=True)
    ca_crt = CERT_DIR / "lab_ca.crt"
    ca_key = CERT_DIR / "lab_ca.key"
    srv_crt = CERT_DIR / "server.crt"
    srv_key = CERT_DIR / "server.key"
    pin_txt = CERT_DIR / "spki_pin.txt"

    if not force and ca_crt.exists() and srv_crt.exists() and srv_key.exists() and pin_txt.exists():
        pin = pin_txt.read_text(encoding="utf-8").strip()
        print(f"[tls] Existing certs present. SPKI pin: {pin}")
        return ca_crt, srv_crt, srv_key, pin

    now = dt.datetime.now(dt.timezone.utc)
    ca_priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "VN"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "OpenGuard Kids Lab CA"),
            x509.NameAttribute(NameOID.COMMON_NAME, "OpenGuard Kids Local Root CA"),
        ]
    )
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)
        .public_key(ca_priv.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(minutes=5))
        .not_valid_after(now + dt.timedelta(days=1825))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_priv.public_key()), critical=False)
        .sign(ca_priv, hashes.SHA256())
    )

    srv_priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    srv_name = x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "VN"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "OpenGuard Kids Studio"),
            x509.NameAttribute(NameOID.COMMON_NAME, "localhost"),
        ]
    )
    sans: list[x509.GeneralName] = [
        x509.DNSName("localhost"),
        x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
        x509.IPAddress(ipaddress.IPv6Address("::1")),
    ]
    for ip in _detect_lan_ips():
        try:
            sans.append(x509.IPAddress(ipaddress.IPv4Address(ip)))
        except ValueError:
            pass

    srv_cert = (
        x509.CertificateBuilder()
        .subject_name(srv_name)
        .issuer_name(ca_name)
        .public_key(srv_priv.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(minutes=5))
        .not_valid_after(now + dt.timedelta(days=825))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.SubjectAlternativeName(sans), critical=False)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=True,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_priv.public_key()), critical=False)
        .sign(ca_priv, hashes.SHA256())
    )

    ca_key.write_bytes(
        ca_priv.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    ca_crt.write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    srv_key.write_bytes(
        srv_priv.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    srv_crt.write_bytes(srv_cert.public_bytes(serialization.Encoding.PEM))

    pin = _spki_pin(srv_cert)
    pin_txt.write_text(pin + "\n", encoding="ascii")
    print(f"[tls] Generated CA & server cert in {CERT_DIR}")
    print(f"[tls] SPKI Pin: {pin}")
    return ca_crt, srv_crt, srv_key, pin


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    generate_certs(force=args.force)


if __name__ == "__main__":
    main()
