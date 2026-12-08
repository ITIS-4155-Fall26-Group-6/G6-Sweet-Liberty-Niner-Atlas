import csv
from sql.models import Calendar_Object
from sql.database import GetCalendarObjectsByMonth, Local_session
from io import StringIO

def buildcsv(calendarObjects):
    header = ['id', 'name', 'start', 'end', 'place', 'info', 'type']

    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(header)
    for event in calendarObjects:
        row = [event.id, event.name, event.start_time, event.end_time, event.place, event.info, event.type]
        writer.writerow(row)
    return buffer.getvalue()
