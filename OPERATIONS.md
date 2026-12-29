# Operations

## Delivery records

Scheduled delivery claims are stored in subscriptions_jobdelivery. A unique key prevents repeating a notification. A pending record may represent a delivered message whose acknowledgment was lost; inspect provider logs before replay. Do not automatically delete or reset pending records. Failed records also require review before retry. This favors avoiding duplicate messages over automatic recovery from ambiguous failures.

## Releases and rollback

Build frontend and backend images from the same reviewed commit. Run CI and migration drift checks first. Back up PostgreSQL using pg_dump --format=custom. Restore into a disposable database using pg_restore --clean --if-exists, then run application smoke tests before accepting the backup. Never test restoration against production.

Apply migrations as a single release step before starting new replicas. Verify /api/health and sign-in plus subscription CRUD with a synthetic account. Roll back application images to the previous immutable tag if smoke tests fail. Check migration compatibility before rolling back; restore a backup only with an explicit data-loss/recovery decision.

A real staging target, deployment credentials, backup destination, and repository administrator access must be supplied to validate external releases, restoration, and required checks.

## Local environment

The default Compose profile currently uses SQLite. PostgreSQL/Redis CI uses hos_project.integration_settings and explicitly named disposable credentials, never backend/.env. Standard pytest uses in-memory SQLite and blocks network access.
