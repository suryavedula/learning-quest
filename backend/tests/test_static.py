import importlib


def test_serves_index_and_spa_fallback(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<html>quest</html>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "a.js").write_text("x")
    monkeypatch.setenv("STATIC_DIR", str(tmp_path))
    import app.main as main
    importlib.reload(main)
    from fastapi.testclient import TestClient
    c = TestClient(main.app)
    assert "quest" in c.get("/").text
    assert c.get("/assets/a.js").text == "x"
    assert "quest" in c.get("/some/page").text
    assert c.get("/api/health").json() == {"ok": True}
    assert c.get("/api/nope").status_code == 404
    monkeypatch.delenv("STATIC_DIR")
    importlib.reload(main)
