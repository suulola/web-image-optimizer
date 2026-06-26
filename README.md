# Web Image Optimizer

Web Image Optimizer converts one static raster source into a private, temporary package of responsive AVIF, WebP, JPEG, and PNG assets with implementation-ready code examples.

The reviewed product and technical baseline begins at [docs/README.md](docs/README.md). The ordered implementation slices begin at [prompts/README.md](prompts/README.md).

## Backend stack

| Dependency | Purpose |
| --- | --- |
| FastAPI | HTTP API |
| Uvicorn | Runs the API server |
| pydantic-settings | Environment-based config |
| Redis | Queue/cache/service dependency |
| Boto3 | S3/MinIO object storage client |
| Celery | Background jobs |
| pyvips | Image conversion/optimization |
| python-multipart | File upload parsing |

## Local development

```bash
cp .env.example .env
docker compose up --build
```

- Web: http://localhost:3000
- API liveness: http://localhost:8000/health/live
- API readiness: http://localhost:8000/health/ready
- MinIO console: http://localhost:9001
