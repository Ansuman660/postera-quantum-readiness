"""Live TLS scanner: certificate details plus a real test for hybrid post-quantum key exchange."""
import ssl, socket, ipaddress, datetime, os, struct
from urllib.parse import urlparse
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import rsa, ec, ed25519, ed448

HRR = bytes.fromhex("CF21AD74E59A6111BE1D8C021E65B891C2A211167ABB8C5E079E09E2C8A8339C")   # fixed value marking a HelloRetryRequest
GROUPS = {0x11EC: "X25519MLKEM768", 0x11EB: "SecP256r1MLKEM768", 0x11ED: "SecP384r1MLKEM1024", 0x6399: "X25519Kyber768Draft00 (older draft)",
          0x001D: "X25519", 0x0017: "secp256r1", 0x0018: "secp384r1"}
HYBRID = {0x11EC, 0x11EB, 0x11ED, 0x6399}

def _host(url):
    h = urlparse(url if "//" in url else "//" + url).hostname
    if not h: raise ValueError("Invalid website address")
    return h

def _ext(t, d): return struct.pack(">HH", t, len(d)) + d
def client_hello(host):
    """TLS 1.3 ClientHello that PREFERS hybrid groups but only sends an X25519 key share.
    A server that supports a hybrid group answers with a HelloRetryRequest naming it; others just pick X25519."""
    h = host.encode(); groups = [0x11EC, 0x11EB, 0x6399, 0x001D, 0x0017]
    sigs = [0x0403, 0x0804, 0x0401, 0x0503, 0x0805, 0x0501, 0x0806, 0x0601]
    exts = (_ext(0, struct.pack(">HBH", len(h) + 3, 0, len(h)) + h)
            + _ext(10, struct.pack(">H", 2 * len(groups)) + b"".join(struct.pack(">H", g) for g in groups))
            + _ext(13, struct.pack(">H", 2 * len(sigs)) + b"".join(struct.pack(">H", g) for g in sigs))
            + _ext(43, b"\x02\x03\x04") + _ext(51, struct.pack(">HHH", 36, 0x001D, 32) + os.urandom(32)))
    body = (b"\x03\x03" + os.urandom(32) + b"\x20" + os.urandom(32) + struct.pack(">H", 6) + b"\x13\x01\x13\x02\x13\x03" + b"\x01\x00"
            + struct.pack(">H", len(exts)) + exts)
    hs = b"\x01" + struct.pack(">I", len(body))[1:] + body
    return b"\x16\x03\x01" + struct.pack(">H", len(hs)) + hs

def _recv(s, n):
    b = b""
    while len(b) < n:
        c = s.recv(n - len(b))
        if not c: raise OSError("connection closed")
        b += c
    return b

def parse_server_reply(typ, data):
    unk = lambda n: {"status": "unknown", "group": "", "note": n}
    if typ == 0x15: return unk("server rejected the test handshake")
    if typ != 0x16 or not data or data[0] != 2: return unk("unexpected reply")
    i = 38; i += 1 + data[i]; i += 3                    # skip version, random, session id, cipher, compression
    el = struct.unpack(">H", data[i:i + 2])[0]; i += 2; end = i + el; grp, ver = None, 0x0303
    while i < end:
        t, l = struct.unpack(">HH", data[i:i + 4]); d = data[i + 4:i + 4 + l]; i += 4 + l
        if t == 43: ver = struct.unpack(">H", d)[0]
        if t == 51: grp = struct.unpack(">H", d[:2])[0]
    if ver != 0x0304: return {"status": "classical", "group": "TLS 1.2 or older", "note": "no TLS 1.3, so no hybrid key exchange"}
    name = GROUPS.get(grp, hex(grp) if grp is not None else "unknown")
    return {"status": "hybrid" if grp in HYBRID else "classical", "group": name, "note": ""}

def detect_pq(ip, host, port=443):
    try:
        with socket.create_connection((ip, port), timeout=8) as s:
            s.settimeout(8); s.sendall(client_hello(host))
            typ, _, ln = struct.unpack(">BHH", _recv(s, 5)); data = _recv(s, ln)
        return parse_server_reply(typ, data)
    except Exception as e:
        return {"status": "unknown", "group": "", "note": f"test failed: {e}"}

def scan_site(url, port=443):
    host = _host(url)
    ips = sorted({ipaddress.ip_address(i[4][0]) for i in socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)}, key=lambda x: x.version)
    public = [ip for ip in ips if ip.is_global]
    if not public:
        raise ValueError(f"{host} resolves to {', '.join(map(str, ips))}, which is not a public internet address. Your network/DNS may be redirecting it, or the site is internal-only.")
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    last = None
    for ip in public:
        try:
            with socket.create_connection((str(ip), port), timeout=8) as s, ctx.wrap_socket(s, server_hostname=host) as t:
                der, tls, cipher = t.getpeercert(True), t.version(), t.cipher()
            break
        except OSError as e: last = e
    else: raise ValueError(f"Could not connect to {host}:{port} ({last})")
    kx = detect_pq(str(ip), host, port)
    cert = x509.load_der_x509_certificate(der); pk = cert.public_key()
    if isinstance(pk, rsa.RSAPublicKey): algo, bits = "RSA", pk.key_size
    elif isinstance(pk, ec.EllipticCurvePublicKey): algo, bits = "ECDSA", pk.curve.key_size
    elif isinstance(pk, (ed25519.Ed25519PublicKey, ed448.Ed448PublicKey)): algo, bits = "ECDSA", 256
    else: algo, bits = "RSA", 2048
    end = getattr(cert, "not_valid_after_utc", None) or cert.not_valid_after.replace(tzinfo=datetime.timezone.utc)
    days = (end - datetime.datetime.now(datetime.timezone.utc)).days
    sig = cert.signature_hash_algorithm.name if cert.signature_hash_algorithm else "unknown"
    return {"host": host, "tls_version": tls, "cipher": cipher[0], "cert_algorithm": algo, "key_size": bits, "signature_hash": sig,
            "days_to_expiry": days, "issuer": cert.issuer.rfc4514_string(), "key_exchange": kx}

def findings(s):
    now, future, kx = [], [], s["key_exchange"]
    if s["tls_version"] in ("TLSv1", "TLSv1.1", "SSLv3"): now.append(("HIGH", f"Outdated {s['tls_version']} is insecure today. Upgrade to TLS 1.3."))
    elif s["tls_version"] == "TLSv1.2": now.append(("LOW", "TLS 1.2 is acceptable, but TLS 1.3 is better (and is needed for quantum-safe key exchange)."))
    if s["cert_algorithm"] == "RSA" and s["key_size"] < 2048: now.append(("HIGH", f"RSA-{s['key_size']} is already weak. Use at least RSA-2048."))
    if s["signature_hash"] in ("sha1", "md5"): now.append(("HIGH", f"Certificate signed with {s['signature_hash'].upper()}, which is broken."))
    if s["days_to_expiry"] < 0: now.append(("HIGH", "Certificate has EXPIRED."))
    elif s["days_to_expiry"] < 30: now.append(("MEDIUM", f"Certificate expires in {s['days_to_expiry']} days."))
    if kx["status"] == "hybrid": future.append(("OK", f"Harvest-now protection: key exchange is quantum-safe ({kx['group']}). Traffic recorded today stays protected."))
    elif kx["status"] == "classical": future.append(("HIGH", f"Harvest-now risk: key exchange is classical ({kx['group']}). Recorded traffic could be decrypted once quantum computers exist. Fix: enable hybrid X25519MLKEM768."))
    else: future.append(("MEDIUM", f"Harvest-now risk could not be verified ({kx['note']}). Check manually: openssl s_client -connect {s['host']}:443 -groups X25519MLKEM768 (OpenSSL 3.5+)."))
    future.append(("MEDIUM", f"Later risk (authentication): the certificate uses {s['cert_algorithm']}-{s['key_size']}. A future quantum computer could forge identities, but this cannot be used on traffic recorded earlier. Plan for post-quantum certificates (ML-DSA) as browsers and certificate authorities adopt them."))
    if "AES_128" in s["cipher"]: future.append(("LOW", "AES-128 is generally considered safe against quantum search; AES-256 adds extra margin."))
    return now, future
