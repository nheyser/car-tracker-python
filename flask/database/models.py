from .db import db
from datetime import datetime
from sqlalchemy import func, or_
from resources.func import time_from_str


class Car(db.Model):
    # Mandatory
    name = db.Column(db.String(50), unique=True, nullable=False, primary_key=True)
    data = db.relationship('Data', cascade='all, delete-orphan', order_by='asc(Data.time)')

    # Calculated
    sum_distance = db.Column(db.Float(5), nullable=True)
    sum_energy = db.Column(db.Float(5), nullable=True)
    sum_costs = db.Column(db.Float(5), nullable=True)
    energy_per_100km = db.Column(db.Float(5), nullable=True)
    costs_per_100km = db.Column(db.Float(5), nullable=True)


    def __repr__(self):
        return f'{self.name}'
        
    def get(car_name):
        return Car.query.filter_by(name=car_name).first()
        
    def update_fields(self):
        # Update Car
        if Data.query.filter(Data.car_name==self.name,Data.charge_type>0).count()>=1:
            self.sum_distance = db.session.query(func.sum(Data.sum_distance)).filter(Data.car_name==self.name,Data.charge_type>0).scalar()
            self.sum_costs = db.session.query(func.sum(Data.sum_costs)).filter(Data.car_name==self.name,Data.charge_type>0).scalar()
            self.sum_energy = db.session.query(func.sum(Data.sum_energy)).filter(Data.car_name==self.name,Data.charge_type>0).scalar()
            self.energy_per_100km = self.sum_energy  / self.sum_distance *100
            self.costs_per_100km = self.sum_costs  / self.sum_distance *100
        return self


class Data(db.Model):
    # Mandatory
    car_name = db.Column(db.String(50), db.ForeignKey('car.name', onupdate="cascade", ondelete="cascade"), nullable=False)
    time = db.Column(db.DateTime, unique=True, nullable=False, primary_key=True)
    odo = db.Column(db.Integer, unique=False, nullable=False)
    charge_type = db.Column(db.Integer, nullable=False)
    charged_energy_car = db.Column(db.Float(5), nullable=False)
    charged_energy_station = db.Column(db.Float(5), nullable=False)
    battery_state = db.Column(db.Float(5), nullable=True)
    price_per_kwh = db.Column(db.Float(5), nullable=False)
    notes = db.Column(db.String(50), nullable=False)

    # Calculated
    price_per_charge=db.Column(db.Float(5), nullable=True)
    sum_distance=db.Column(db.Float(5), nullable=True)
    sum_energy=db.Column(db.Float(5), nullable=True)
    sum_costs=db.Column(db.Float(5), nullable=True)
    calc_energy_per_100km=db.Column(db.Float(5), nullable=True)
    calc_costs_per_100km=db.Column(db.Float(5), nullable=True)

    def is_first_entry(self):
        if Data.query.filter(Data.car_name==self.car_name).count() == 0:
            return True
        elif Data.query.filter(Data.car_name==self.car_name).first().time == self.time:
            return True
        else:
            return False

    def validate_odo(self):
        if Data.query.filter(Data.car_name==self.car_name).first().time != self.time:
            odo_previous = Data.query.filter(Data.car_name==self.car_name,Data.time<self.time).order_by(Data.time.desc()).first().odo
            if not self.odo >= odo_previous:
                raise ValueError("Error - Odo not consistent")
            return True

    def element_from_request(car, request):
        if not request.form:
            # API
            data = Data(
                car_name=car.name,
                time=datetime.strptime(request.json['time'],'%Y-%m-%dT%H:%M:%S'),
                odo=request.json['odo'],
                charge_type=request.json['charge_type'],
                charged_energy_car=request.json['charged_energy_car'],
                charged_energy_station=request.json['charged_energy_station'],
                price_per_kwh=request.json['price_per_kwh'],
                notes=request.json['notes'],
            )

            # Optional
            if ('battery_state' in request.json):
                data.battery_state=request.json['battery_state']

        else:
            # Form
            data = Data(
                car_name=car.name,
                time = time_from_str(request.form.get('time')),
                odo = int(request.form.get('odo')),
                charge_type = int(request.form.get('charge_type')),     
                charged_energy_car = float(request.form.get('charged_energy_car')),        
                charged_energy_station = float(request.form.get('charged_energy_station')),
                battery_state=float(request.form.get('battery_state')),
                price_per_kwh = float(request.form.get('price_per_kwh')),
                notes = str(request.form.get('notes'))
            )

        return data

    def calc_fields(self):
        car = Car.get(self.car_name)
        data = self
        if data.is_first_entry():
            data = self.calc_fields_mandatory()
            data = self.calc_fields_optional(reset=True)
        elif data.validate_odo():
            data = self.calc_fields_mandatory()
            data = self.calc_fields_optional()
            car = car.update_fields()
        
        return car, data

    def calc_fields_mandatory(self):
        # Calc Fields without known SoC
        self.price_per_charge = self.price_per_kwh * self.charged_energy_station

        return self

    def calc_fields_optional(self, reset=False):
        if reset == False and self.charge_type>0:
            # sum_distance
            odo_previous = Data.query.filter(Data.car_name==self.car_name,Data.time<self.time, or_(Data.charge_type>0, Data.charge_type==-1)).order_by(Data.time.desc()).first().odo
            self.sum_distance = self.odo - odo_previous

            # sum_energy_per_charge
            # sum_costs_per_charge
            self.sum_energy = self.charged_energy_station
            self.sum_costs = self.price_per_charge
            for element in Data.query.filter(Data.car_name==self.car_name,Data.time<self.time).order_by(Data.time.desc()).all():
                if (element.charge_type == 0):
                    self.sum_energy += element.charged_energy_station
                    self.sum_costs += element.price_per_charge
                else:
                    self.sum_energy += element.battery_state - self.battery_state 
                    break
            # energy_per_100km
            self.calc_energy_per_100km = self.sum_energy / self.sum_distance * 100

            # costs_per_100km
            self.calc_costs_per_100km = self.sum_costs / self.sum_distance * 100
        else:
            self.sum_distance = None
            self.sum_energy = None
            self.sum_costs = None
            self.calc_energy_per_100km = None
            self.calc_costs_per_100km = None
        return self

