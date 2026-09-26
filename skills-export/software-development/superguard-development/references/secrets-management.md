# SuperGuard Secret Management with GPG

## Overview
Store sensitive configuration (Telegram bot tokens, API keys, JWT secrets) in GPG-encrypted files rather than plaintext .env files.

## Key Generation
```bash
# Generate RSA 4096 key (no passphrase for automation)
gpg --batch --gen-key <<'EOF'
Key-Type: RSA
Key-Length: 4096
Subkey-Type: RSA
Subkey-Length: 4096
Name-Real: Your Name
Name-Email: your@email.com
Expire-Date: 0
%no-protection
%commit
EOF
```

## Encrypt Config
```bash
# Encrypt plaintext config to .gpg file
gpg --encrypt --recipient "your@email.com" --output secrets/sguard.env.gpg plaintext.env

# Decrypt at runtime (stdout)
gpg --decrypt secrets/sguard.env.gpg

# Decrypt and source into environment
export $(gpg --decrypt secrets/sguard.env.gpg | xargs)
```

## Usage in SuperGuard
- Master encrypted config: `/home/thomas/SuperGuard/secrets/sguard.env.gpg`
- Working config: `/home/thomas/SuperGuard/sguard.env` (gitignored)
- CI/CD: Decrypt in pipeline with GPG key as secret

## Security Notes
- Never commit plaintext secrets
- Only .gpg files in git
- GPG key passphrase optional for automation (stored in CI secret)
- Rotate keys periodically