from database.ma import ma

class CarSchema(ma.Schema):
    class Meta:
        fields = ("name",)

class DataSchema(ma.Schema):
    class Meta:
        fields = ("time", "odo", "charge_type", "charged_energy_car", "charged_energy_station", "battery_state", "price_per_kwh", "notes")