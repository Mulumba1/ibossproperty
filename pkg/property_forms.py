from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, TextAreaField, SelectField, DecimalField, SelectMultipleField, IntegerField
from wtforms.validators import DataRequired, Optional, InputRequired
from flask_wtf.file import MultipleFileField, FileAllowed




class PropertyForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired()])
    description = TextAreaField("Description", validators=[Optional()])
    size = StringField("Size (e.g., 500 sqm)", validators=[Optional()])
    bedrooms = IntegerField("No of Bedrooms", validators=[Optional()])
    category = SelectField("Category", coerce=int, validators=[DataRequired()])
    property_type = SelectField(
        "Property Type",
        coerce=int,
        validators=[DataRequired(message="Please select a property type")]
    )
    property_subtype = StringField(
        "Property Subtype (e.g., bungalow, duplex, commercial)",
        validators=[Optional()]
    )
    is_distress = SelectField(
        "Is this a distress sale?",
        choices=[("no", "No"), ("yes", "Yes")],
        validators=[DataRequired()]
    )
    purpose = SelectField(
        "Purpose",
        choices=[("sale", "For Sale"), ("rent", "For Rent")],
        validators=[DataRequired()]
    )
    price = DecimalField("Outright Payment Price (₦)",validators=[Optional()])
    city = SelectField("City", coerce=int, validators=[DataRequired()])
    state = SelectField("State", coerce=int, validators=[DataRequired()])
    features = SelectMultipleField("Features", coerce=int)
    images = MultipleFileField(
        "Upload Images",
        validators=[FileAllowed(["jpg", "jpeg", "png"], "Images only!")]
    )
    submit = SubmitField("Add Property")
