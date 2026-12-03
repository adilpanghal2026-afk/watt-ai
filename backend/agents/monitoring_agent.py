class MonitoringAgent:
    """Collects a sensor snapshot and stores it as a historical reading."""

    name = "Monitoring Agent"

    def __init__(self, database, sensor_simulator):
        self.database = database
        self.sensor_simulator = sensor_simulator

    def collect(self, room_id):
        classroom = self.database.get_classroom(room_id)
        if not classroom:
            raise KeyError("Classroom not found.")
        devices = self.database.get_devices(room_id)
        reading = self.sensor_simulator.generate(classroom, devices)
        return self.database.add_reading(room_id, reading)
