from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="voter")  # voter or admin
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    votes = db.relationship("Vote", back_populates="user", cascade="all, delete-orphan")
    elections_created = db.relationship("Election", back_populates="creator")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    def __repr__(self) -> str:
        return f"<User {self.username}>"


class Election(db.Model):
    __tablename__ = "elections"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="draft")  # draft, open, closed
    start_at = db.Column(db.DateTime, nullable=True)
    end_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    creator = db.relationship("User", back_populates="elections_created")
    candidates = db.relationship(
        "Candidate", back_populates="election", cascade="all, delete-orphan", order_by="Candidate.id"
    )
    votes = db.relationship("Vote", back_populates="election", cascade="all, delete-orphan")

    def is_open_now(self, now=None) -> bool:
        now = now or datetime.utcnow()
        if self.status != "open":
            return False
        if self.start_at and now < self.start_at:
            return False
        if self.end_at and now > self.end_at:
            return False
        return True

    @property
    def total_votes(self) -> int:
        return len(self.votes)

    def __repr__(self) -> str:
        return f"<Election {self.title} ({self.status})>"


class Candidate(db.Model):
    __tablename__ = "candidates"

    id = db.Column(db.Integer, primary_key=True)
    election_id = db.Column(db.Integer, db.ForeignKey("elections.id"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)

    election = db.relationship("Election", back_populates="candidates")
    votes = db.relationship("Vote", back_populates="candidate", cascade="all, delete-orphan")

    @property
    def vote_count(self) -> int:
        return len(self.votes)

    def __repr__(self) -> str:
        return f"<Candidate {self.name}>"


class Vote(db.Model):
    __tablename__ = "votes"
    __table_args__ = (
        db.UniqueConstraint("user_id", "election_id", name="uq_vote_user_election"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    election_id = db.Column(db.Integer, db.ForeignKey("elections.id"), nullable=False, index=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey("candidates.id"), nullable=False, index=True)
    cast_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    user = db.relationship("User", back_populates="votes")
    election = db.relationship("Election", back_populates="votes")
    candidate = db.relationship("Candidate", back_populates="votes")

    def __repr__(self) -> str:
        return f"<Vote user={self.user_id} election={self.election_id}>"


@login_manager.user_loader
def load_user(user_id: str):
    if not user_id:
        return None
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None
