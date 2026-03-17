
from flask_wtf import FlaskForm
from wtforms import DateTimeField, DecimalField, IntegerField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, Regexp
from wtforms_sqlalchemy.fields import QuerySelectField
from datetime import datetime

from database.models import Car

def car_choices():
    return Car.query.all()


class AddCarForm(FlaskForm):
    name = StringField('Name', [DataRequired(), Length(min=4, max=25),Regexp('\w+', message='Name can contain only alphanumeric characters (and _, -).')])
    submit = SubmitField("Submit")

class EditCarForm(FlaskForm):
    name = StringField('Name', [DataRequired(), Length(min=4, max=25),Regexp('\w+', message='Name can contain only alphanumeric characters (and _, -).')])
    submit = SubmitField("Submit")

class DeleteCarForm(FlaskForm):
    submit = SubmitField("Yes")

class DataForm(FlaskForm):
    car = QuerySelectField(u'Car', query_factory=car_choices)
    time = DateTimeField(format="%Y-%m-%dT%H:%M:%S", default=datetime.now)
    odo = IntegerField()
    charge_type = DecimalField(places=0)
    charged_energy_car = DecimalField(places=3)
    charged_energy_station = DecimalField(places=3)
    battery_state = DecimalField(places=3)
    price_per_kwh = DecimalField(places=2)
    notes = StringField()
    submit = SubmitField()

class DeleteDataForm(FlaskForm):
    submit = SubmitField("Yes")

 