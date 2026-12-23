"""Sinh CA tự ký và chứng chỉ máy chủ cho phòng lab (F5.3).

Chạy: python tools/gen_certs.py [--force] [--out certs] [--host 192.168.1.10]
- Không ghi đè chứng chỉ đã có trừ khi có --force (chạy lại setup.bat nhiều lần không hỏng).
- SAN gồm localhost, 127.0.0.1 và các IP LAN của máy để điện thoại trong cùng mạng mở được dashboard.
- Ghi SHA-256 của SubjectPublicKeyInfo máy chủ vào server_pin.txt để agent ghim.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import ipaddress
import socket
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID


def spki_sha256(cert: x509.Certificate) -> str:
    """Trả về SHA-256 (hex) của khóa công khai dạng SPKI DER — giá trị agent ghim."""
    der = cert.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    return hashlib.sha256(der).hexdigest()


def lan_ips() -> list[str]:
    """Liệt kê IPv4 của máy (không gửi gì ra mạng, chỉ hỏi hệ điều hành)."""
    ips: set[str] = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    return sorted(ip for ip in ips if not ip.startswith("127."))


def _write_key(path: Path, key) -> None:
    path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )


def _key_usage(ca: bool) -> x509.KeyUsage:
    return x509.KeyUsage(
        digital_signature=True, key_cert_sign=ca, crl_sign=ca, content_commitment=False,
        key_encipherment=False, data_encipherment=False, key_agreement=not ca,
        encipher_only=False, decipher_only=False,
    )


def generate(out: Path, force: bool = False, extra_hosts: list[str] | None = None,
             common_name: str = "OGK Server") -> str:
    """Sinh bộ chứng chỉ vào thư mục out. Trả về pin SHA-256 của máy chủ."""
    out.mkdir(parents=True, exist_ok=True)
    server_crt = out / "server.crt"
    if server_crt.exists() and not force:
        cert = x509.load_pem_x509_certificate(server_crt.read_bytes())
        pin = spki_sha256(cert)
        (out / "server_pin.txt").write_text(pin, encoding="ascii")
        print(f"Chung chi da ton tai, giu nguyen. Pin: {pin}")
        return pin

    pin_file = out / "server_pin.txt"
    if pin_file.exists() and (out / "ca.crt").exists() and not (out / "ca.key").exists() and not force:
        # Máy của trẻ: pin và CA vừa được chép từ máy chủ sang. Sinh bộ mới ở đây sẽ ghi đè và làm hỏng việc ghép đôi.
        print("Day la may cua tre (co server_pin.txt va ca.crt cua may chu) - giu nguyen.")
        return pin_file.read_text(encoding="ascii").strip()

    now = dt.datetime.now(dt.timezone.utc)
    ca_key = ec.generate_private_key(ec.SECP256R1())
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "OGK Lab CA"),
                         x509.NameAttribute(NameOID.ORGANIZATION_NAME, "OGK Lab")])
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(ca_name).issuer_name(ca_name)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(days=1))
        .not_valid_after(now + dt.timedelta(days=825))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(_key_usage(ca=True), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    srv_key = ec.generate_private_key(ec.SECP256R1())
    sans: list[x509.GeneralName] = [x509.DNSName("localhost"),
                                    x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]
    for ip in lan_ips():
        sans.append(x509.IPAddress(ipaddress.ip_address(ip)))
    for host in extra_hosts or []:
        try:
            sans.append(x509.IPAddress(ipaddress.ip_address(host)))
        except ValueError:
            sans.append(x509.DNSName(host))
    srv_cert = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)]))
        .issuer_name(ca_name)
        .public_key(srv_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(days=1))
        .not_valid_after(now + dt.timedelta(days=397))
        .add_extension(x509.SubjectAlternativeName(sans), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(_key_usage(ca=False), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()),
                       critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    _write_key(out / "ca.key", ca_key)
    (out / "ca.crt").write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    _write_key(out / "server.key", srv_key)
    server_crt.write_bytes(srv_cert.public_bytes(serialization.Encoding.PEM))
    pin = spki_sha256(srv_cert)
    (out / "server_pin.txt").write_text(pin, encoding="ascii")
    print(f"Da sinh chung chi vao {out}. Pin may chu: {pin}")
    return pin


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Sinh chung chi phong lab OGK")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "certs"))
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--host", action="append", default=[], help="Them SAN (ten mien hoac IP)")
    args = ap.parse_args()
    generate(Path(args.out), args.force, args.host)
