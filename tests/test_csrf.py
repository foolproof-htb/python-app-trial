import pytest
from app import app, init_db


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setattr("app.DB", db_path)
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = True
    app.config["SECRET_KEY"] = "test-secret-key"
    with app.test_client() as client:
        with app.app_context():
            init_db()
        yield client


def get_csrf_token(client):
    """GETリクエストでCSRFトークンを取得する"""
    response = client.get("/")
    assert response.status_code == 200
    html = response.data.decode()
    # csrf_token の値を抽出
    start = html.find('name="csrf_token" value="') + len('name="csrf_token" value="')
    end = html.find('"', start)
    return html[start:end]


def test_index_page_contains_csrf_token(client):
    """インデックスページにCSRFトークンが含まれていること"""
    response = client.get("/")
    assert response.status_code == 200
    assert b"csrf_token" in response.data


def test_create_with_valid_csrf(client):
    """有効なCSRFトークンでタスクを作成できること"""
    token = get_csrf_token(client)
    response = client.post(
        "/create",
        data={"title": "テストタスク", "csrf_token": token},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "テストタスク".encode() in response.data


def test_create_without_csrf_rejected(client):
    """CSRFトークンなしのPOSTが拒否されること"""
    response = client.post("/create", data={"title": "不正なタスク"})
    assert response.status_code == 400


def test_create_with_invalid_csrf_rejected(client):
    """無効なCSRFトークンのPOSTが拒否されること"""
    response = client.post(
        "/create",
        data={"title": "不正なタスク", "csrf_token": "invalid-token"},
    )
    assert response.status_code == 400


def test_toggle_with_valid_csrf(client):
    """有効なCSRFトークンで完了状態を切り替えられること"""
    token = get_csrf_token(client)
    client.post("/create", data={"title": "切り替えテスト", "csrf_token": token})

    response = client.get("/")
    html = response.data.decode()
    token = get_csrf_token(client)
    # todo id を取得
    import re
    ids = re.findall(r'/toggle/(\d+)', html)
    assert ids, "タスクが見つからない"
    todo_id = ids[0]

    response = client.post(
        f"/toggle/{todo_id}",
        data={"csrf_token": token},
        follow_redirects=True,
    )
    assert response.status_code == 200


def test_toggle_without_csrf_rejected(client):
    """CSRFトークンなしのトグルが拒否されること"""
    response = client.post("/toggle/1")
    assert response.status_code == 400


def test_delete_with_valid_csrf(client):
    """有効なCSRFトークンでタスクを削除できること"""
    token = get_csrf_token(client)
    client.post("/create", data={"title": "削除テスト", "csrf_token": token})

    response = client.get("/")
    html = response.data.decode()
    token = get_csrf_token(client)
    import re
    ids = re.findall(r'/delete/(\d+)', html)
    assert ids, "タスクが見つからない"
    todo_id = ids[0]

    response = client.post(
        f"/delete/{todo_id}",
        data={"csrf_token": token},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "削除テスト".encode() not in response.data


def test_delete_without_csrf_rejected(client):
    """CSRFトークンなしの削除が拒否されること"""
    response = client.post("/delete/1")
    assert response.status_code == 400


def test_update_with_valid_csrf(client):
    """有効なCSRFトークンでタスクを更新できること"""
    token = get_csrf_token(client)
    client.post("/create", data={"title": "更新前", "csrf_token": token})

    response = client.get("/")
    html = response.data.decode()
    token = get_csrf_token(client)
    import re
    ids = re.findall(r'/update/(\d+)', html)
    assert ids, "タスクが見つからない"
    todo_id = ids[0]

    response = client.post(
        f"/update/{todo_id}",
        data={"title": "更新後", "csrf_token": token},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "更新後".encode() in response.data


def test_update_without_csrf_rejected(client):
    """CSRFトークンなしの更新が拒否されること"""
    response = client.post("/update/1", data={"title": "不正更新"})
    assert response.status_code == 400
