from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, TextAreaField, SelectField, DecimalField
from wtforms.validators import DataRequired,Optional
from flask_wtf.file import FileField, FileAllowed

class LandForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired()])
    description = TextAreaField("Description", validators=[Optional()])
    image = FileField("Upload Images", validators=[FileAllowed(["jpg", "jpeg", "png"], "Images only!")])
    size = StringField("Size (e.g. 500 sqm)", validators=[DataRequired()])
    land_type = SelectField("Type", choices=[('residential', 'Residential'),
    ('commercial', 'Commercial'),('agricultural', 'Agricultural')], validators=[DataRequired()])
    purpose = SelectField("Purpose", choices=[('sale', 'For Sale'),('rent', 'For Rent')
    ], validators=[DataRequired()])
    outright_payment_price = DecimalField("Outright Payment Price (₦)", validators=[DataRequired()])
    installment_payment_price = DecimalField("Installment Payment Price (₦)", validators=[Optional()])
    duration = StringField("Duration (if installment)", validators=[Optional()])
    city = StringField("City", validators=[DataRequired()])
    state_id = SelectField("State", coerce=int, validators=[DataRequired()])
    lga_id = SelectField("LGA", coerce=int, validators=[DataRequired()])
    features = TextAreaField("Features (comma-separated)", validators=[Optional()])
    submit = SubmitField("Upload Land")