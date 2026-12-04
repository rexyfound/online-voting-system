from app.extensions import db
from app.models import Election, Vote
from app.services.voting import cast_vote, get_results

from tests.conftest import add_candidate, create_election, create_user, login


def test_cast_vote_success_and_prevents_duplicate(app, client):
    with app.app_context():
        voter = create_user()
        election = create_election(status="open")
        c1 = add_candidate(election, name="Alice")
        add_candidate(election, name="Bob")

        result = cast_vote(voter, election, c1.id)
        assert result.ok is True
        assert Vote.query.filter_by(user_id=voter.id, election_id=election.id).count() == 1

        result2 = cast_vote(voter, election, c1.id)
        assert result2.ok is False
        assert "already voted" in result2.message.lower()
        assert Vote.query.filter_by(user_id=voter.id, election_id=election.id).count() == 1


def test_cannot_vote_when_election_closed(app):
    with app.app_context():
        voter = create_user()
        election = create_election(status="closed")
        c1 = add_candidate(election, name="Alice")

        result = cast_vote(voter, election, c1.id)
        assert result.ok is False
        assert "not currently open" in result.message.lower()
        assert Vote.query.count() == 0


def test_cannot_vote_for_candidate_from_other_election(app):
    with app.app_context():
        voter = create_user()
        e1 = create_election(title="E1", status="open")
        e2 = create_election(title="E2", status="open")
        c1 = add_candidate(e1, name="Alice")
        c2 = add_candidate(e2, name="Bob")

        result = cast_vote(voter, e1, c2.id)
        assert result.ok is False
        assert "invalid candidate" in result.message.lower()
        assert Vote.query.count() == 0

        result_ok = cast_vote(voter, e1, c1.id)
        assert result_ok.ok is True


def test_results_tally(app):
    with app.app_context():
        v1 = create_user("v1", "v1@example.com")
        v2 = create_user("v2", "v2@example.com")
        v3 = create_user("v3", "v3@example.com")
        election = create_election(status="open")
        c1 = add_candidate(election, name="Alice")
        c2 = add_candidate(election, name="Bob")

        assert cast_vote(v1, election, c1.id).ok
        assert cast_vote(v2, election, c1.id).ok
        assert cast_vote(v3, election, c2.id).ok

        results = get_results(election)
        by_name = {r["candidate"].name: r for r in results}
        assert by_name["Alice"]["count"] == 2
        assert by_name["Bob"]["count"] == 1
        assert sum(r["count"] for r in results) == 3


def test_vote_route_and_results_visibility(app, client):
    with app.app_context():
        admin = create_user("admin1", "admin1@example.com", role="admin")
        voter = create_user("voter1", "voter1@example.com", role="voter")
        election = create_election(status="open", created_by=admin.id)
        c1 = add_candidate(election, name="Alice")
        add_candidate(election, name="Bob")
        election_id = election.id
        candidate_id = c1.id

    # Voter logs in and votes
    login(client, "voter1", "password123")
    resp = client.post(
        f"/elections/{election_id}/vote",
        data={"candidate_id": str(candidate_id)},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"vote has been recorded" in resp.data.lower()

    # Duplicate vote blocked via route
    resp2 = client.post(
        f"/elections/{election_id}/vote",
        data={"candidate_id": str(candidate_id)},
        follow_redirects=True,
    )
    assert b"already voted" in resp2.data.lower()

    # Results hidden from voter while open
    resp3 = client.get(f"/elections/{election_id}/results", follow_redirects=True)
    assert b"results are available after the election is closed" in resp3.data.lower()

    # Close election and results become visible
    with app.app_context():
        election = db.session.get(Election, election_id)
        election.status = "closed"
        db.session.commit()

    resp4 = client.get(f"/elections/{election_id}/results", follow_redirects=True)
    assert resp4.status_code == 200
    assert b"Results:" in resp4.data
    assert b"Alice" in resp4.data
