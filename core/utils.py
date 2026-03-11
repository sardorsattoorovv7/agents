from django.utils import timezone
import calendar

def month_range(date=None):
    if date is None:
        date = timezone.now().date()
    
    first_day = date.replace(day=1)
    last_day_num = calendar.monthrange(date.year, date.month)[1]
    last_day = date.replace(day=last_day_num)
    
    return first_day, last_day