import pytest

from app import create_app
from app.extensions import db
from app.models import Candidate, Election, User


@pytest.fixture()
def app():
    app = create_app("testing")
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def runner(app):
    return app.test_cli_runner()


def create_user(username="voter1", email="voter1@example.com", password="password123", role="voter"):
    user = User(username=username, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def create_election(title="Test Election", status="open", created_by=None):
    election = Election(title=title, description="Test election", status=status, created_by=created_by)
    db.session.add(election)
    db.session.commit()
    return election


def add_candidate(election, name="Candidate", description=None):
    candidate = Candidate(election_id=election.id, name=name, description=description)
    db.session.add(candidate)
    db.session.commit()
    return candidate


def login(client, username, password):
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )
