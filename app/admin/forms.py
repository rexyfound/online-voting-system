from flask_wtf import FlaskForm
from wtforms import DateTimeLocalField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional


class ElectionForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=200)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=5000)])
    status = SelectField(
        "Status",
        choices=[("draft", "Draft"), ("open", "Open"), ("closed", "Closed")],
        validators=[DataRequired()],
        default="draft",
    )
    start_at = DateTimeLocalField(
        "Start time (optional)", format="%Y-%m-%dT%H:%M", validators=[Optional()]
    )
    end_at = DateTimeLocalField(
        "End time (optional)", format="%Y-%m-%dT%H:%M", validators=[Optional()]
    )
    submit = SubmitField("Save Election")

    def validate(self, extra_validators=None):
        if not super().validate(extra_validators=extra_validators):
            return False
        if self.start_at.data and self.end_at.data and self.end_at.data < self.start_at.data:
            self.end_at.errors.append("End time must be after start time.")
            return False
        return True


class CandidateForm(FlaskForm):
    name = StringField("Candidate name", validators=[DataRequired(), Length(max=120)])
    description = TextAreaField("Description / manifesto", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Add Candidate")
