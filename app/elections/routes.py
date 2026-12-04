from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Election
from app.services.voting import cast_vote, get_results, get_user_vote

elections_bp = Blueprint("elections", __name__, template_folder="../templates/elections")


def can_view_results(election: Election) -> bool:
    if current_user.is_authenticated and getattr(current_user, "is_admin", False):
        return True
    return election.status == "closed"


@elections_bp.route("/elections")
@login_required
def list_elections():
    query = Election.query.order_by(Election.created_at.desc())
    if not getattr(current_user, "is_admin", False):
        query = query.filter(Election.status != "draft")
    elections = query.all()
    voted_map = {}
    if current_user.is_authenticated:
        for e in elections:
            voted_map[e.id] = get_user_vote(current_user, e) is not None
    return render_template("elections/list.html", elections=elections, voted_map=voted_map)


@elections_bp.route("/elections/<int:election_id>")
@login_required
def detail(election_id: int):
    election = db.session.get(Election, election_id)
    if not election:
        abort(404)
    if election.status == "draft" and not getattr(current_user, "is_admin", False):
        abort(404)
    user_vote = get_user_vote(current_user, election)
    return render_template(
        "elections/detail.html",
        election=election,
        user_vote=user_vote,
        can_view=can_view_results(election),
    )


@elections_bp.route("/elections/<int:election_id>/vote", methods=["POST"])
@login_required
def vote(election_id: int):
    election = db.session.get(Election, election_id)
    if not election:
        abort(404)
    if election.status == "draft" and not getattr(current_user, "is_admin", False):
        abort(404)
    candidate_id_raw = request.form.get("candidate_id", "")
    try:
        candidate_id = int(candidate_id_raw)
    except (TypeError, ValueError):
        flash("Please select a valid candidate.", "danger")
        return redirect(url_for("elections.detail", election_id=election.id))

    result = cast_vote(current_user, election, candidate_id)
    flash(result.message, "success" if result.ok else "danger")
    if result.ok:
        return redirect(url_for("elections.detail", election_id=election.id))
    return redirect(url_for("elections.detail", election_id=election.id))


@elections_bp.route("/elections/<int:election_id>/results")
@login_required
def results(election_id: int):
    election = db.session.get(Election, election_id)
    if not election:
        abort(404)
    if election.status == "draft" and not getattr(current_user, "is_admin", False):
        abort(404)
    if not can_view_results(election):
        flash("Results are available after the election is closed.", "warning")
        return redirect(url_for("elections.detail", election_id=election.id))
    results_data = get_results(election)
    total_votes = sum(r["count"] for r in results_data)
    return render_template(
        "elections/results.html",
        election=election,
        results=results_data,
        total_votes=total_votes,
    )
