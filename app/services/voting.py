from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Candidate, Election, User, Vote


@dataclass
class VoteResult:
    ok: bool
    message: str


def get_user_vote(user: User, election: Election) -> Vote | None:
    return Vote.query.filter_by(user_id=user.id, election_id=election.id).first()


def can_user_vote(user: User, election: Election, now: datetime | None = None) -> tuple[bool, str]:
    now = now or datetime.utcnow()
    if not user or not user.is_authenticated:
        return False, "You must be logged in to vote."
    if not election:
        return False, "Election not found."
    if not election.is_open_now(now):
        return False, "This election is not currently open for voting."
    if not election.candidates:
        return False, "This election has no candidates."
    if get_user_vote(user, election):
        return False, "You have already voted in this election."
    return True, "OK"


def cast_vote(user: User, election: Election, candidate_id: int, now: datetime | None = None) -> VoteResult:
    allowed, reason = can_user_vote(user, election, now=now)
    if not allowed:
        return VoteResult(False, reason)

    candidate = db.session.get(Candidate, candidate_id)
    if not candidate or candidate.election_id != election.id:
        return VoteResult(False, "Invalid candidate selection.")

    vote = Vote(user_id=user.id, election_id=election.id, candidate_id=candidate.id, cast_at=now or datetime.utcnow())
    db.session.add(vote)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return VoteResult(False, "You have already voted in this election.")
    return VoteResult(True, "Your vote has been recorded successfully.")


def get_results(election: Election) -> list[dict]:
    counts = {c.id: 0 for c in election.candidates}
    rows = (
        db.session.query(Vote.candidate_id, db.func.count(Vote.id))
        .filter(Vote.election_id == election.id)
        .group_by(Vote.candidate_id)
        .all()
    )
    for candidate_id, count in rows:
        counts[candidate_id] = int(count)

    total = sum(counts.values())
    results = []
    for candidate in election.candidates:
        count = counts.get(candidate.id, 0)
        percent = (count / total * 100.0) if total else 0.0
        results.append(
            {
                "candidate": candidate,
                "count": count,
                "percent": round(percent, 2),
            }
        )
    # Sort by votes desc, then name
    results.sort(key=lambda r: (-r["count"], r["candidate"].name.lower()))
    return results
