from django import forms
from django.utils.safestring import mark_safe


class Select2Widget(forms.Select):
    """Basic Select2 widget with search functionality"""
    
    def __init__(self, attrs=None, choices=()):
        default_attrs = {'class': 'select2'}
        if attrs:
            default_attrs.update(attrs)
        super().__init__(attrs=default_attrs, choices=choices)


class AdvancedSelect2Widget(forms.Select):
    """Advanced Select2 widget with enhanced filtering"""
    
    def __init__(self, attrs=None, choices=(), category=None, keywords=None):
        default_attrs = {'class': 'advanced-select2'}
        
        # Добавяме data атрибути за по-добро търсене
        if category:
            default_attrs['data-category'] = category
        if keywords:
            default_attrs['data-keywords'] = keywords
            
        if attrs:
            default_attrs.update(attrs)
        super().__init__(attrs=default_attrs, choices=choices)


class Select2MultipleWidget(forms.SelectMultiple):
    """Multiple selection Select2 widget"""
    
    def __init__(self, attrs=None, choices=()):
        default_attrs = {'class': 'select2'}
        if attrs:
            default_attrs.update(attrs)
        super().__init__(attrs=default_attrs, choices=choices)


# Form field shortcuts
class Select2ChoiceField(forms.ChoiceField):
    widget = Select2Widget


class AdvancedSelect2ChoiceField(forms.ChoiceField):
    def __init__(self, *args, category=None, keywords=None, **kwargs):
        kwargs['widget'] = AdvancedSelect2Widget(category=category, keywords=keywords)
        super().__init__(*args, **kwargs)


class Select2MultipleChoiceField(forms.MultipleChoiceField):
    widget = Select2MultipleWidget


# Legacy compatibility - добавяме DataSelect за обратна съвместимост
class DataSelect(forms.Select):
    """Legacy DataSelect widget for backward compatibility"""
    pass


class ToolTipSelect(forms.Select):
    """Legacy ToolTipSelect widget for backward compatibility"""
    pass