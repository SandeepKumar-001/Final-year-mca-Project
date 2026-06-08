from django import template
from ..emoji_config import get_icon, get_summary_icon

register = template.Library()

@register.simple_tag
def icon(key):
    """Return professional icon by key"""
    return get_icon(key)

@register.simple_tag
def summary_icon(summary_type):
    """Return icon for summary type"""
    return get_summary_icon(summary_type)

@register.filter
def icon_class(key, css_class=''):
    """Return icon with CSS class"""
    icon = get_icon(key)
    return f'<span class="{css_class}">{icon}</span>'
