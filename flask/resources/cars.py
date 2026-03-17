from flask import request
from flask_restful import Resource, abort

from database.models import Car
from database.db import db
from database.schema import CarSchema
from resources.errors import CarAlreadyExistsError


car_schema = CarSchema()
cars_schema = CarSchema(many=True)


class CarsResource(Resource):
    def get(self):
        cars = Car.query.all()
        return cars_schema.dump(cars)

    def post(self):
        new_car = Car(
            name=request.json['name']
        )
        if not Car.query.get(new_car.name):
            db.session.add(new_car)
            db.session.commit()
            return car_schema.dump(new_car)
        else:
            raise CarAlreadyExistsError


class CarResource(Resource):
    def get(self, car_name):
        car = Car.query.get_or_404(car_name)
        return car_schema.dump(car)

    def patch(self, car_name):
        car = Car.query.get_or_404(car_name)

        if 'name' in request.json:
            car.name = request.json['name']


        db.session.commit()
        return car_schema.dump(car)

 

    def delete(self, car_name):
        car = Car.query.get_or_404(car_name)
        db.session.delete(car)
        db.session.commit()
        return '', 204
    

