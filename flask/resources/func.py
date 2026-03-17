from datetime import datetime

def time_from_timestamp(time):
    return datetime.fromtimestamp(time)

def time_from_str(str):
    return datetime.strptime(str,'%Y-%m-%dT%H:%M:%S')

def str_from_time(time):
    return time.strftime('%Y-%m-%dT%H:%M:%S')
