from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, BooleanField, SubmitField
from flask_wtf.file import FileField, FileAllowed
from wtforms.validators import DataRequired, URL

class AdvertisementForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired()])
    alt_text = StringField("Alt Text")
    link_url = StringField("Link URL", validators=[DataRequired(), URL()])
    placement_type = SelectField("Placement", choices=[("sidebar", "Sidebar"), ("in_content", "In Content")], validators=[DataRequired()])
    image = FileField("Image", validators=[FileAllowed(["jpg", "jpeg", "png"], "Images only!")])
    is_active = BooleanField("Active")
    submit = SubmitField("Save")
