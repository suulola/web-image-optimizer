# Storage lifecycle policy

Application cleanup is responsible for the product retention guarantees:

- Completed job artifacts expire 24 hours after completion by default.
- Failed and cancelled job artifacts are cleaned after 15 minutes by default.
- Abandoned uploads expire after 30 minutes.
- Abandoned analyzed jobs expire after 24 hours.
- Signed download URLs expire after 5 minutes.

Object storage lifecycle rules are a defense-in-depth safeguard, not the primary retention mechanism.

For local MinIO, `docker-compose.yml` configures best-effort lifecycle rules for the `quarantine/` and `jobs/` prefixes with a 72-hour expiration. The command is non-fatal locally so older MinIO client syntax does not block development startup.

For production S3-compatible storage, configure lifecycle rules that delete all objects under `quarantine/` and `jobs/` after 72 hours, including current objects, noncurrent versions, delete markers, replicated objects, and incomplete multipart uploads. Keep bucket versioning and replication disabled unless the production lifecycle policy explicitly removes recoverable copies within the same retention window.
