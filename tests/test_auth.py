from app.extensions import db
from app.models import User

from tests.conftest import create_user, login


def test_register_and_login_flow(client, app):
    resp = client.post(
        "/register",
        data={
            "username": "newvoter",
            "email": "newvoter@example.com",
            "password": "secret123",
            "confirm_password": "secret123",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"registration successful" in resp.data.lower()

    with app.app_context():
        user = User.query.filter_by(username="newvoter").first()
        assert user is not None
        assert user.role == "voter"
        assert user.check_password("secret123")

    resp2 = login(client, "newvoter", "secret123")
    assert resp2.status_code == 200
    assert b"logged in successfully" in resp2.data.lower()


def test_admin_route_requires_admin(client, app):
    with app.app_context():
        create_user("voterx", "voterx@example.com", password="password123", role="voter")

    login(client, "voterx", "password123")
    resp = client.get("/admin/")
    assert resp.status_code == 403
