from __future__ import annotations

from fastapi.testclient import TestClient

from web_image_optimizer.api.app import app


def test_api_docs_are_versioned_and_grouped_by_tags() -> None:
    client = TestClient(app)

    legacy_docs = client.get("/docs")
    docs = client.get("/api/v1/docs")
    openapi = client.get("/api/v1/openapi.json")

    assert legacy_docs.status_code == 404
    assert docs.status_code == 200
    assert openapi.status_code == 200

    schema = openapi.json()
    assert schema["info"]["title"] == "Web Image Optimizer API"
    assert schema["info"]["version"] == "0.1.0"
    assert [tag["name"] for tag in schema["tags"]] == [
        "Health",
        "Session",
        "Configuration",
        "Jobs",
        "Statistics",
    ]
    assert schema["paths"]["/health/live"]["get"]["tags"] == ["Health"]
    assert schema["paths"]["/api/v1/session"]["post"]["tags"] == ["Session"]
    assert schema["paths"]["/api/v1/config"]["get"]["tags"] == ["Configuration"]
    assert schema["paths"]["/api/v1/jobs"]["post"]["tags"] == ["Jobs"]
    assert schema["paths"]["/api/v1/stats/images-processed"]["get"]["tags"] == ["Statistics"]
    assert _response_schema(schema, "/health/live", "get", "200") == {
        "$ref": "#/components/schemas/LivenessResponse"
    }
    assert _response_schema(schema, "/health/ready", "get", "200") == {
        "$ref": "#/components/schemas/ReadinessResponse"
    }
    assert _response_schema(schema, "/api/v1/session", "post", "201") == {
        "$ref": "#/components/schemas/SessionResponse"
    }
    assert _response_schema(schema, "/api/v1/config", "get", "200") == {
        "$ref": "#/components/schemas/ConfigResponse"
    }
    assert _response_schema(schema, "/api/v1/jobs", "post", "201") == {
        "$ref": "#/components/schemas/CreateJobResponse"
    }
    assert _response_schema(schema, "/api/v1/jobs/{job_id}", "get", "200") == {
        "$ref": "#/components/schemas/JobStatusResponse"
    }
    assert _response_schema(schema, "/api/v1/jobs/{job_id}/conversion", "post", "202") == {
        "$ref": "#/components/schemas/ConversionQueuedResponse"
    }
    assert _response_schema(schema, "/api/v1/jobs/{job_id}/manifest", "get", "200") == {
        "$ref": "#/components/schemas/PublicManifestResponse"
    }
    assert _response_schema(schema, "/api/v1/jobs/{job_id}/downloads", "post", "200") == {
        "$ref": "#/components/schemas/DownloadResponse"
    }


def _response_schema(
    schema: dict[str, object],
    path: str,
    method: str,
    status_code: str,
) -> dict[str, str]:
    paths = schema["paths"]
    assert isinstance(paths, dict)
    path_item = paths[path]
    assert isinstance(path_item, dict)
    operation = path_item[method]
    assert isinstance(operation, dict)
    responses = operation["responses"]
    assert isinstance(responses, dict)
    response = responses[status_code]
    assert isinstance(response, dict)
    content = response["content"]
    assert isinstance(content, dict)
    json_content = content["application/json"]
    assert isinstance(json_content, dict)
    response_schema = json_content["schema"]
    assert isinstance(response_schema, dict)
    return response_schema
