from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.decorators import admin_required
from app.extensions import db
from app.models import Candidate, Election

from .forms import CandidateForm, ElectionForm

admin_bp = Blueprint("admin", __name__, template_folder="../templates/admin")


@admin_bp.route("/")
@admin_required
def dashboard():
    elections = Election.query.order_by(Election.created_at.desc()).all()
    return render_template("admin/dashboard.html", elections=elections)


@admin_bp.route("/elections/new", methods=["GET", "POST"])
@admin_required
def create_election():
    form = ElectionForm()
    if form.validate_on_submit():
        election = Election(
            title=form.title.data.strip(),
            description=(form.description.data or "").strip() or None,
            status=form.status.data,
            start_at=form.start_at.data,
            end_at=form.end_at.data,
            created_by=current_user.id,
        )
        db.session.add(election)
        db.session.commit()
        flash("Election created. Add candidates next.", "success")
        return redirect(url_for("admin.manage_candidates", election_id=election.id))
    return render_template("admin/election_form.html", form=form, mode="create")


@admin_bp.route("/elections/<int:election_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_election(election_id: int):
    election = db.session.get(Election, election_id)
    if not election:
        abort(404)
    form = ElectionForm(obj=election)
    if form.validate_on_submit():
        election.title = form.title.data.strip()
        election.description = (form.description.data or "").strip() or None
        election.status = form.status.data
        election.start_at = form.start_at.data
        election.end_at = form.end_at.data
        db.session.commit()
        flash("Election updated.", "success")
        return redirect(url_for("admin.dashboard"))
    return render_template("admin/election_form.html", form=form, mode="edit", election=election)


@admin_bp.route("/elections/<int:election_id>/candidates", methods=["GET", "POST"])
@admin_required
def manage_candidates(election_id: int):
    election = db.session.get(Election, election_id)
    if not election:
        abort(404)
    form = CandidateForm()
    if form.validate_on_submit():
        candidate = Candidate(
            election_id=election.id,
            name=form.name.data.strip(),
            description=(form.description.data or "").strip() or None,
        )
        db.session.add(candidate)
        db.session.commit()
        flash("Candidate added.", "success")
        return redirect(url_for("admin.manage_candidates", election_id=election.id))
    return render_template("admin/candidates.html", election=election, form=form)


@admin_bp.route("/elections/<int:election_id>/candidates/<int:candidate_id>/delete", methods=["POST"])
@admin_required
def delete_candidate(election_id: int, candidate_id: int):
    election = db.session.get(Election, election_id)
    if not election:
        abort(404)
    candidate = db.session.get(Candidate, candidate_id)
    if not candidate or candidate.election_id != election.id:
        abort(404)
    if election.votes:
        flash("Cannot delete candidates after votes have been cast in this election.", "danger")
        return redirect(url_for("admin.manage_candidates", election_id=election.id))
    db.session.delete(candidate)
    db.session.commit()
    flash("Candidate removed.", "success")
    return redirect(url_for("admin.manage_candidates", election_id=election.id))


@admin_bp.route("/elections/<int:election_id>/status", methods=["POST"])
@admin_required
def set_status(election_id: int):
    election = db.session.get(Election, election_id)
    if not election:
        abort(404)
    status = request.form.get("status", "").strip().lower()
    if status not in {"draft", "open", "closed"}:
        flash("Invalid status.", "danger")
        return redirect(url_for("admin.dashboard"))
    if status == "open" and not election.candidates:
        flash("Add at least one candidate before opening an election.", "warning")
        return redirect(url_for("admin.manage_candidates", election_id=election.id))
    election.status = status
    db.session.commit()
    flash(f"Election status set to '{status}'.", "success")
    return redirect(request.referrer or url_for("admin.dashboard"))
