from resources.cars import CarResource, CarsResource
from resources.data import DataResource, DatasResource, PrintResource

def initialize_routes(api):
    api.add_resource(CarsResource, '/cars')
    api.add_resource(CarResource, '/cars/<string:car_name>')
    api.add_resource(DataResource, '/cars/<string:car_name>/data')
    api.add_resource(DatasResource, '/cars/<string:car_name>/data/all')
    api.add_resource(PrintResource, '/cars/<string:car_name>/data/print')