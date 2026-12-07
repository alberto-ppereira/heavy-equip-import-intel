#!/usr/bin/env bash
# Completa a cadeia de certificados de balanca.mdic.gov.br sem desativar o TLS.
# O servidor não envia o certificado intermediário; este script o baixa pelo
# endereço oficial indicado no próprio certificado (campo AIA "CA Issuers") e
# gera certs/ca-bundle.pem = CAs do certifi + intermediário.
# Uso (na raiz do projeto, com o .venv ativo): bash scripts/build_ca_bundle.sh
set -euo pipefail
HOST=balanca.mdic.gov.br
mkdir -p certs

AIA=$(echo | openssl s_client -connect "$HOST:443" -servername "$HOST" 2>/dev/null \
      | openssl x509 -noout -text | grep -m1 "CA Issuers" | sed 's/.*URI://')
if [ -z "$AIA" ]; then
  echo "Não encontrei o endereço do intermediário no certificado." >&2; exit 1
fi
echo "Intermediário: $AIA"
curl -fsSL "$AIA" -o certs/intermediate.bin

# O arquivo pode vir em DER, PEM ou PKCS#7; tenta os três formatos.
openssl x509 -inform DER -in certs/intermediate.bin -out certs/intermediate.pem 2>/dev/null \
 || openssl x509 -inform PEM -in certs/intermediate.bin -out certs/intermediate.pem 2>/dev/null \
 || openssl pkcs7 -inform DER -in certs/intermediate.bin -print_certs -out certs/intermediate.pem

openssl x509 -in certs/intermediate.pem -noout -subject -issuer
cat "$(python -m certifi)" certs/intermediate.pem > certs/ca-bundle.pem

python - <<'EOF'
import requests
r = requests.head("https://balanca.mdic.gov.br/balanca/bd/tabelas/UF.csv",
                  verify="certs/ca-bundle.pem", timeout=60)
print("Teste TLS com verificação ativa:", r.status_code)
EOF
