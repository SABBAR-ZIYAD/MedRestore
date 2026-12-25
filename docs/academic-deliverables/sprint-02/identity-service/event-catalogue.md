# Catalogue des Événements Métier — Identity Service (`:8081`)

## Statut : Non applicable (justifié techniquement)

`identity-service` **ne produit ni ne consomme aucun événement asynchrone RabbitMQ** :
- Aucun client AMQP (`amqp-client`, `spring-boot-starter-amqp`) n'est déclaré dans `services/identity-service/pom.xml`.
- Aucune table `outbox_messages` ni worker planifié `@Scheduled` n'existe dans `identity_db` (`V1__identity_mvp_schema.sql`).
- Toutes ses interactions sont purement synchrones via HTTP/REST (`AuthController`, `ProfileController`, `InternalAuthController`) et JDBC vers `identity_db`.

Cette séparation garantit la simplicité de la chaîne d'authentification et isole la base `identity_db` des cycles de messagerie image/restauration.
