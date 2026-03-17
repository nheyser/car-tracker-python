class CarAlreadyExistsError(Exception):
    pass

errors = {
    'CarAlreadyExistsError': {
        'message': "A car with that name already exists.",
        'status': 409,
    }
}