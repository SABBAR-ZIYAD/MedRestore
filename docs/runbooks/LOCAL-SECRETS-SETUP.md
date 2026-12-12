# Local secrets and certificate setup — P02.02

This is preparation for a disposable local backend lab. Keep all actual values on the developer machine. The repository's `.env.example` lists required names with empty values; the current Java scaffolds do not consume these values yet. Compose and service-specific injection will be wired in later tasks.

1. Copy `.env.example` to `.env` and fill it locally. `.env` is Git-ignored. Use distinct high-entropy values for the database, broker, S3 and scoped service credentials. Use a separate high-entropy `CSRF_SIGNING_SECRET`. Do not paste values into chat, logs, or commits.
2. Create a local `secrets/` directory. It is Git-ignored. Restrict access to your account and the processes that need the files. Set `JWT_PRIVATE_KEY_PATH`, `JWT_PUBLIC_KEY_PATH`, `TLS_CERT_PATH`, and `TLS_KEY_PATH` in `.env` to actual file paths. The preflight resolves relative paths against `.env`'s directory.
3. With an installed OpenSSL 3 CLI, create an RS256 signing key pair locally:

   ```powershell
   openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out secrets/jwt-private.pem
   openssl pkey -in secrets/jwt-private.pem -pubout -out secrets/jwt-public.pem
   ```

   Identity alone will receive the private key; Gateway and validating services will receive the public key. The code that enforces this boundary is a later task. [OpenSSL key-generation reference](https://docs.openssl.org/master/man1/openssl-genpkey/).
4. For a local HTTPS lab, create a local CA and a localhost certificate with SANs for the names used:

   ```powershell
   openssl req -x509 -newkey rsa:2048 -sha256 -noenc -days 365 -keyout secrets/local-ca.key -out secrets/local-ca.crt -subj '/CN=MedRestore Local CA' -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,cRLSign'
   openssl req -x509 -newkey rsa:2048 -sha256 -noenc -days 30 -CA secrets/local-ca.crt -CAkey secrets/local-ca.key -keyout secrets/localhost.key -out secrets/localhost.crt -subj '/CN=localhost' -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1,IP:::1' -addext 'basicConstraints=critical,CA:FALSE' -addext 'extendedKeyUsage=serverAuth'
   ```

   Check the chain with `openssl verify -CAfile secrets/local-ca.crt secrets/localhost.crt` and inspect the SAN with `openssl x509 -in secrets/localhost.crt -noout -ext subjectAltName`. Trust only the local CA certificate through your own machine's trust procedure; keep its private key local. HTTPS edge packaging remains subject to P02.07 review. [OpenSSL request options](https://docs.openssl.org/3.4/man1/openssl-req/), [certificate extensions](https://docs.openssl.org/3.4/man5/x509v3_config/).
5. Run `./scripts/Test-LocalConfig.ps1 -EnvFile .env` in PowerShell. It checks required names and referenced file existence without printing values. It does not verify entropy, certificate trust, key/certificate matching, or application injection; later integration tests must do that.

The approved local browser origin is exact scheme/host/port, normally `https://localhost:8443`, and should be entered as `TRUSTED_ORIGIN`. HTTP is only an explicit loopback synthetic-data development exception. See [EC-09](../decisions/EDGE-CASE-REGISTER.md) for cookie/Origin rules.

| Credential group | Intended recipient when injection is implemented |
|---|---|
| Admin bootstrap | Identity only, initial creation |
| JWT private key, CSRF signing secret | Identity only |
| JWT public key | Gateway and validating Java services |
| Database passwords | Owning Java service only; Postgres initialization receives what it needs |
| Broker credentials | RabbitMQ initialization and each matching producer/consumer only |
| S3 credentials | Asset only; SeaweedFS initialization receives what it needs |
| Scoped service token | Only approved caller and receiving service for its scope |
| TLS private key/certificate | TLS edge only |

Before service startup, verify each service rejects missing mandatory credentials and that no private service route or management port is publicly exposed. Those runtime checks are not yet possible with the scaffold-only applications.
