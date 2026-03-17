import os

from flask import Flask, Blueprint, request, flash, render_template, redirect, abort, url_for, make_response
from flask_restful import Api
from flask_bootstrap import Bootstrap5

from database.db import initialize_db
from database.ma import initialize_ma
from resources.routes import initialize_routes
from resources.errors import errors
from resources.forms import AddCarForm, EditCarForm, DeleteCarForm, DeleteDataForm

from database.models import Car
from database.models import Data
from database.db import db

from resources.func import time_from_timestamp, time_from_str, str_from_time
from datetime import datetime

from io import StringIO
import csv

app = Flask(__name__)

docker_environment = os.getenv("DOCKER_ENVIRONMENT", "").lower() in ("1", "true", "yes")
default_db_host = "car-tracker-mariadb" if docker_environment else "127.0.0.1"
default_db_port = "3306" if docker_environment else "3309"

db_user = os.getenv("DB_USER", "car-tracker")
db_password = os.getenv("DB_PASSWORD", "change-me")
db_host = os.getenv("DB_HOST", default_db_host)
db_port = os.getenv("DB_PORT", default_db_port)
db_name = os.getenv("DB_NAME", "car_tracker")

app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
    "SQLALCHEMY_DATABASE_URI",
    f"mariadb+mariadbconnector://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}",
)
app.config['SECRET_KEY'] = os.getenv("SECRET_KEY", "change-me")

if docker_environment:
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'pool_size': 10, 'pool_recycle': 60, 'pool_pre_ping': True}

initialize_db(app)
initialize_ma(app)
api_bp = Blueprint('api', __name__)
core_bp = Blueprint('core', __name__)
api = Api(api_bp, errors=errors)

# Bootstrap
bootstrap = Bootstrap5()
bootstrap.init_app(app)


@core_bp.route('/')
def index():
    cars = Car.query.all()
    return render_template("index.html", cars=cars, form_add=AddCarForm(), form_edit=EditCarForm(), form_delete=DeleteCarForm())

@core_bp.route('/add_car', methods=['POST'])
def add_car():
    form = AddCarForm(request.form)
    if form.validate_on_submit():
        car = Car(name=request.form.get('name'))
        db.session.add(car)
        db.session.commit()
    return redirect(url_for('core.index'))


@core_bp.route('/edit_car/<car_name>', methods=['POST'])
def edit_car(car_name):
    form = EditCarForm(request.form)
    if form.validate_on_submit():
        car = Car.query.filter_by(name=car_name).one()
        car.name = request.form.get('name') 
        db.session.commit()
    return redirect(url_for('core.index'))

@core_bp.route('/delete_car/<car_name>', methods=['POST'])
def delete_car(car_name):
    form = DeleteCarForm(request.form)
    if form.validate_on_submit():
        car = Car.query.filter_by(name=car_name).one()
        db.session.delete(car)
        db.session.commit()
        return redirect(url_for('core.index'))

@core_bp.route('/<car_name>/data')
def data(car_name):
    form = DeleteDataForm(request.form)
    page = request.args.get('page', default=1, type=int)
    per_page = request.args.get('per_page', default=20, type=int)
    per_page = min(max(per_page, 1), 100)

    pagination = Data.query.filter_by(car_name=car_name).order_by(Data.time.desc()).paginate(
        page=page,
        per_page=per_page,
        error_out=False,
    )
    return render_template(
        "data.html",
        car_name=car_name,
        data=pagination.items,
        pagination=pagination,
        per_page=per_page,
        now=str_from_time(datetime.now()),
        form_data_delete=form,
    )

@core_bp.route('/<car_name>/data/add', methods=['POST'])
@core_bp.route('/<car_name>/data/update/<int:timestamp>', methods=['POST'])
def add_update_data(car_name, timestamp=None):
    if not request.form:
        abort(400)

    page = request.form.get('page', default=1, type=int)
    per_page = request.form.get('per_page', default=20, type=int)
    if page is None or page < 1:
        page = 1
    if per_page is None:
        per_page = 20
    per_page = min(max(per_page, 1), 100)
    
    car = Car.get(car_name)

    if timestamp==None:
        data = Data.element_from_request(car, request)
        car, data = data.calc_fields()
        db.session.add(data)
        db.session.commit()
    else:  
        data = Data.query.filter_by(car_name=car_name, time=time_from_timestamp(timestamp)).one()
        data_new = Data.element_from_request(car, request)

        if data.time != data_new.time:
            db.session.delete(data)
        
        car, data = data_new.calc_fields()
        db.session.merge(data)
        db.session.commit()
   
    db.Session.object_session(car).merge(car)
    db.Session.object_session(car).commit()
    return redirect(url_for("core.data", car_name=car_name, page=page, per_page=per_page))


@core_bp.route('/<car_name>/data/csv-export', methods=['GET'])
def csv_export_data(car_name):
    si = StringIO()
    cw = csv.writer(si, delimiter=";")
    cw.writerow(["time", "odo", "charged_energy_car", "charged_energy_station", "charge_type", "battery_state", "price_per_kwh", "notes"])
    for data in Data.query.filter_by(car_name=car_name).all():
        cw.writerow([data.time.strftime('%Y-%m-%dT%H:%M:%S'), data.odo, data.charged_energy_car, data.charged_energy_station, data.charge_type, data.battery_state,data.price_per_kwh, data.notes]
    )
    
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename={}.csv".format(car_name)
    output.headers["Content-type"] = "text/csv"
    return output


@core_bp.route('/<car_name>/data/delete/<int:timestamp>', methods=['POST'])
def delete_data(car_name, timestamp):
    if not request.form:
        abort(400)

    page = request.form.get('page', default=1, type=int)
    per_page = request.form.get('per_page', default=20, type=int)
    if page is None or page < 1:
        page = 1
    if per_page is None:
        per_page = 20
    per_page = min(max(per_page, 1), 100)

    data = Data.query.filter_by(car_name=car_name, time=time_from_timestamp(timestamp)).one()
    if data is None:
        abort(404)
        
    db.session.delete(data)
    db.session.commit()
    return redirect(url_for("core.data", car_name=car_name, page=page, per_page=per_page))


initialize_routes(api)


app.register_blueprint(api_bp, url_prefix='/api')
app.register_blueprint(core_bp, url_prefix='/')

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True)


