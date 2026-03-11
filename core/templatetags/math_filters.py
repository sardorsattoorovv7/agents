from django import template

register = template.Library()

@register.filter(name="divide")
def divide(value, arg):
    try:
        return float(value) / float(arg)
    except (TypeError, ValueError, ZeroDivisionError):
        return 0
