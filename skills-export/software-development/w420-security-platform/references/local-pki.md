# Local PKI (openssl) pitfalls — pki.rs

The app runs its own CA (`openssl ca`) under `~/.w420/pki/` (dir 700, files 600, DB `~/.w420/pki.db`). Rules that cost time when forgotten:

- **Bake SAN into the per-cert `openssl.cnf` as literal values** (e.g. `subjectAltName=DNS:w420.test,IP:10.9.8.7`), never via `$ENV::SAN` — `openssl ca -revoke` re-reads the config and dies on `undefined variable` otherwise.
- **Create the `crlnumber` file at CA init** — `openssl ca -gencrl` fails without it. Protect `crl()` against its absence anyway.
- **CN parsing must accept both `CN = name` and `CN=name`** — openssl prints both depending on config spacing; a single-format regex silently drops the subject.
- Revocation check: `openssl verify -crl_check -CAfile ca.crt -CRLfile crl.pem cert.crt` must print `certificate revoked` after `openssl ca -revoke` — verify this live once per change, not just that `revoke` exits 0.
- CA key: RSA-2048/SHA-256, 3650 days, `basicConstraints=CA:TRUE`; leaf certs get SAN + short validity; CRL rotated with `default_crl_days=30`.
