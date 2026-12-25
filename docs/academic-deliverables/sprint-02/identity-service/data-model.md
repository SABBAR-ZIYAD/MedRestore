# Modèle de Données (ERD) — Identity Service (`identity_db`)

Diagramme associé : [DB-01-identity.drawio](diagrams/drawio/DB-01-identity.drawio) · [PNG](diagrams/png/DB-01-identity.png) · [SVG](diagrams/svg/DB-01-identity.svg).
Source vérifiée : `services/identity-service/src/main/resources/db/migration/V1__identity_mvp_schema.sql`.

## Tables et contraintes vérifiées

1. **`users`** :
   - `id` (`UUID`, `PK`)
   - `email` (`VARCHAR(254)`, `NOT NULL`, `UNIQUE`, `CHECK (email = lower(btrim(email)) AND btrim(email) <> '')`)
   - `full_name` (`VARCHAR(150)`, `NOT NULL`, `CHECK (btrim(full_name) <> '')`)
   - `password_hash` (`TEXT`, `NOT NULL`) — hachage Argon2id
   - `status` (`VARCHAR(16)`, `NOT NULL`, `CHECK (status IN ('ACTIVE','DISABLED'))`)
   - `created_at` (`TIMESTAMPTZ`, `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP`)
2. **`roles`** :
   - `id` (`UUID`, `PK`), `name` (`VARCHAR(32)`, `NOT NULL`, `UNIQUE`, `CHECK (name IN ('ROLE_USER','ROLE_ADMIN'))`)
   - Données initiales insérées par migration : `ROLE_USER` et `ROLE_ADMIN` (`ON CONFLICT DO NOTHING`).
3. **`user_roles`** :
   - Clé primaire composite `(user_id, role_id)` (`FK → users(id)`, `FK → roles(id)`).
4. **`sessions`** :
   - `id` (`UUID`, `PK`), `user_id` (`UUID`, `NOT NULL`, `FK → users(id)`), `expires_at` (`TIMESTAMPTZ`, `NOT NULL`), `revoked_at` (`TIMESTAMPTZ`), `created_at` (`TIMESTAMPTZ`, `NOT NULL`)
   - Contrainte d'ordre temporel et index partiel `sessions_active_user_idx (user_id, id) WHERE revoked_at IS NULL`.
5. **`refresh_tokens`** :
   - `id` (`UUID`, `PK`), `session_id` (`UUID`, `NOT NULL`, `UNIQUE`, `FK → sessions(id)`), `token_hash` (`TEXT`, `NOT NULL`, `UNIQUE`), `expires_at` (`TIMESTAMPTZ`, `NOT NULL`), `created_at` (`TIMESTAMPTZ`, `NOT NULL`).
   - Relation **1–1** avec `sessions` garantissant qu'un seul jeton de rafraîchissement actif existe par session (rotation par `DELETE`/`INSERT` ou `UPDATE` atomique).
