from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.static import mount_frontend


def make(tmp_path, with_index=True):
    if with_index:
        (tmp_path / "assets").mkdir()
        (tmp_path / "index.html").write_text("<html>APP</html>")
        (tmp_path / "assets" / "a.js").write_text("console.log(1)")
    (tmp_path.parent / "secret.txt").write_text("nope")
    app = FastAPI()

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app, mount_frontend(app, tmp_path)


def test_serves_index_assets_and_spa_fallback(tmp_path):
    app, mounted = make(tmp_path)
    c = TestClient(app)
    assert mounted
    assert "APP" in c.get("/").text
    assert "APP" in c.get("/some/client/route").text
    assert c.get("/assets/a.js").text == "console.log(1)"
    assert c.head("/").status_code == 200


def test_api_routes_still_win_and_unknown_api_is_404(tmp_path):
    app, _ = make(tmp_path)
    c = TestClient(app)
    assert c.get("/health").json() == {"status": "ok"}
    r = c.get("/api/nothing")
    assert r.status_code == 404 and "APP" not in r.text


def test_cannot_escape_the_static_folder(tmp_path):
    app, _ = make(tmp_path)
    c = TestClient(app)
    assert "nope" not in c.get("/..%2fsecret.txt").text
    assert "nope" not in c.get("/../secret.txt").text


def test_no_mount_without_a_build(tmp_path):
    app, mounted = make(tmp_path, with_index=False)
    assert not mounted
    assert TestClient(app).get("/").status_code == 404