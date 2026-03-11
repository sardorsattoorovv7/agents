# app/templatetags/custom_filters.py
from django import template

register = template.Library()

from django import template

register = template.Library()

@register.filter
def multiply(value, arg):
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def divide(value, arg):
    try:
        arg = float(arg)
        if arg == 0:
            return 0
        return float(value) / arg
    except (ValueError, TypeError):
        return 0

@register.filter
def get_item(dictionary, key):
    """Dictionary'dan key orqali qiymat olish"""
    return dictionary.get(key, 0)

@register.filter
def slice_million(value):
    """Million formatida ko'rsatish"""
    try:
        if value >= 1000000:
            return f"{(value / 1000000):.1f}"
        return f"{(value / 1000):.1f}"
    except:
        return "0"