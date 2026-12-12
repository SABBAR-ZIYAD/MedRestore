#!/bin/sh
set -eu

: "${IDENTITY_DB_PASSWORD:?required}"
: "${ASSET_DB_PASSWORD:?required}"
: "${RESTORATION_DB_PASSWORD:?required}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres \
  -v identity_password="$IDENTITY_DB_PASSWORD" \
  -v asset_password="$ASSET_DB_PASSWORD" \
  -v restoration_password="$RESTORATION_DB_PASSWORD" <<'SQL'
CREATE ROLE identity_user LOGIN PASSWORD :'identity_password';
CREATE ROLE asset_user LOGIN PASSWORD :'asset_password';
CREATE ROLE restoration_user LOGIN PASSWORD :'restoration_password';

CREATE DATABASE identity_db OWNER identity_user;
CREATE DATABASE asset_db OWNER asset_user;
CREATE DATABASE restoration_db OWNER restoration_user;

REVOKE ALL ON DATABASE identity_db FROM PUBLIC;
REVOKE ALL ON DATABASE asset_db FROM PUBLIC;
REVOKE ALL ON DATABASE restoration_db FROM PUBLIC;
GRANT CONNECT ON DATABASE identity_db TO identity_user;
GRANT CONNECT ON DATABASE asset_db TO asset_user;
GRANT CONNECT ON DATABASE restoration_db TO restoration_user;
SQL
