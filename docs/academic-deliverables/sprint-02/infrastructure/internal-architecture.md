# Architecture Interne — Infrastructure Transverse

Diagramme associé : [IA-infrastructure.drawio](diagrams/drawio/IA-infrastructure.drawio) · [PNG](diagrams/png/IA-infrastructure.png) · [SVG](diagrams/svg/IA-infrastructure.svg).

L'infrastructure technique regroupe quatre composants de routage, découverte et configuration sans base de données propre :

1. **Nginx Edge & Frontend Statique (`infrastructure/nginx/nginx.conf`, `frontend/nginx.conf`, `:443`)** :
   - Termine TLS 1.2/1.3, sert les 6 pages HTML statiques et les modules ES (`/js`, `/css`) avec en-têtes `Content-Security-Policy`, `X-Frame-Options: DENY` et `X-Content-Type-Options: nosniff`.
   - Proxifie `/api/` vers `api-gateway:8080` (`client_max_body_size 11m`), en transmettant `X-Request-Id` et `X-Forwarded-*`.
2. **API Gateway WebFlux (`gateway/`, `:8080`)** :
   - `GatewayAccessFilter` (`GlobalFilter`, ordre `-100`) applique la *allowlist* stricte de 20 routes regex (`/api/auth/**`, `/api/users/me`, `/api/admin/**` prévu, `/api/assets/**`, `/api/restorations/**`, `/api/models`) et retourne `404 ProblemDetails` hors liste.
   - `TokenVerifier` valide signature RS256, `iss`, `aud` et `exp`, puis `WebClient` interroge `POST /internal/auth/session/validate` (timeout 3 s) et injecte l'en-tête interne `X-Service-Token`.
   - `PublicRoutes` (`RouteLocator`) route `lb://identity-service`, `lb://asset-service` et `lb://restoration-service` **en conservant le préfixe `/api`** (aucun `StripPrefix`).
3. **Discovery Server (`infrastructure/discovery-server/`, `:8761`)** :
   - `DiscoveryServerApplication` (`@EnableEurekaServer`) assure l'enregistrement des instances Java et la résolution `lb://`.
4. **Config Server (`infrastructure/config-server/`, `:8888`)** :
   - `ConfigServerApplication` (`@EnableConfigServer`) fonctionne avec le profil `native` pointant sur `./config-repo/*.yml`.
