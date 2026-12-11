from django import template

register = template.Library()

@register.filter
def split(value, delimiter=','):
    """Custom split filter since Django doesn't have one built-in."""
    return value.split(delimiter)

@register.filter
def get_item(dictionary, key):
    """Get item from dict by key."""
    return dictionary.get(key)

