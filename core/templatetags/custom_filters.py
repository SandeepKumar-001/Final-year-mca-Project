from django import template

register = template.Library()

@register.filter
def linecount(value):
    """
    Returns the number of lines in the given string
    """
    if not value:
        return 0
    return len(str(value).splitlines())
