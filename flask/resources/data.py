from flask import request, render_template, Response
from flask_restful import Resource, abort
from datetime import datetime

from database.models import Data, Car
from database.db import db
from database.schema import DataSchema
from pandas import DataFrame

data_schema = DataSchema()
    
class DataResource(Resource):
    def post(self,car_name):
        car = Car.get(car_name)
        data = Data.element_from_request(car, request)

        car, data = data.calc_fields()
        
        db.session.merge(data)
        db.session.commit()
        db.Session.object_session(car).merge(car)
        db.Session.object_session(car).commit()

        return "OK"


class DatasResource(Resource):
    def get(self, car_name):
        page = request.args.get('page', default=1, type=int)
        per_page = request.args.get('per_page', default=20, type=int)
        per_page = min(max(per_page, 1), 100)

        pagination = Data.query.filter_by(car_name=car_name).order_by(Data.time.desc()).paginate(
            page=page,
            per_page=per_page,
            error_out=False,
        )

        return {
            "items": [DataSchema().dump(data) for data in pagination.items],
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev,
        }
    
class PrintResource(Resource):
    def get(self, car_name):
        datas = Data.query.filter_by(car_name=car_name).all()
        df = DataFrame([vars(d) for d in datas])
        resp = Response(response= render_template('simple.html',  tables=[df.to_html(classes='data', header="true")]),
        status=200,
        mimetype="text/html")
        return resp
