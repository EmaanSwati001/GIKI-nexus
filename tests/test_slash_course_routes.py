from fastapi.testclient import TestClient

from backend.app.main import app


def test_slash_course_code_routes():
    with TestClient(app) as client:
        for path in [
            "/api/v1/courses/CS325/SE201",
            "/api/v1/courses/CS325%2FSE201",
            "/api/v1/courses/CE222/CS223",
        ]:
            resp = client.get(path)
            assert resp.status_code == 200, f"{path} -> {resp.status_code}: {resp.text}"
            assert "/" in resp.json()["code"]

        for suffix in ["prerequisites", "related", "resources"]:
            for code in ["CS325/SE201", "CS325%2FSE201"]:
                resp = client.get(f"/api/v1/courses/{code}/{suffix}")
                assert resp.status_code == 200, f"{code}/{suffix} -> {resp.status_code}: {resp.text}"

        # Unknown slash course still returns 404
        assert client.get("/api/v1/courses/NONEXISTENT/CODE").status_code == 404


def test_graph_subgraph_slash_and_case_insensitive():
    with TestClient(app) as client:
        resp_slash = client.get("/api/v1/graph/entity/course/CS325/SE201?depth=1")
        assert resp_slash.status_code == 200
        assert len(resp_slash.json()["nodes"]) > 0

        resp_encoded = client.get("/api/v1/graph/entity/course/CS325%2FSE201?depth=1")
        assert resp_encoded.status_code == 200
        assert len(resp_encoded.json()["nodes"]) > 0

        resp_lower = client.get("/api/v1/graph/entity/course/cs112?depth=1")
        assert resp_lower.status_code == 200
        assert any(n["id"] == "course:CS112" for n in resp_lower.json()["nodes"])
