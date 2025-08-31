# =============================================================================
# ПРИМЕРИ ЗА ИЗПОЛЗВАНЕ НА НОВАТА SELECT2 СИСТЕМА
# =============================================================================

from django import forms
from django.contrib import admin
from qatrack.qatrack_core.widgets import (
    Select2Widget, 
    AdvancedSelect2Widget, 
    Select2ChoiceField,
    AdvancedSelect2ChoiceField
)

# =============================================================================
# МЕТОД 1: Чрез Admin Media клас (препоръчително за цели админ страници)
# =============================================================================

class TestListAdmin(admin.ModelAdmin):
    """Пример: Добавяне на Select2 към цяла админ страница"""
    
    class Media:
        js = (
            'admin/js/jquery.init.js',
            'jquery/js/jquery.min.js',
            'select2/js/select2.full.min.js',
            'qatrack_core/js/custom_select2_init.js',  # ← Ключовия файл
        )
        css = {
            'all': ('select2/css/select2.css',),
        }


# =============================================================================
# МЕТОД 2: Чрез Custom Form с Widget-и (за специфични полета)
# =============================================================================

class TestForm(forms.ModelForm):
    """Пример: Персонализирана форма с Select2 полета"""
    
    # Основно Select2 поле
    category = forms.ChoiceField(
        choices=[('mv', 'MV'), ('kv', 'kV'), ('imaging', 'Imaging')],
        widget=Select2Widget()
    )
    
    # Усъвършенствано Select2 поле с data атрибути
    test_type = forms.ChoiceField(
        choices=[
            ('linear', 'Линейност'), 
            ('constancy', 'Постоянство'),
            ('output', 'Изходна доза')
        ],
        widget=AdvancedSelect2Widget(
            category='QC Test',
            keywords='линейност,постоянство,доза'
        )
    )
    
    # Използване на готовите field класове
    unit = Select2ChoiceField(
        choices=[('unit1', 'Linac 1'), ('unit2', 'Linac 2')],
        required=False
    )
    
    frequency = AdvancedSelect2ChoiceField(
        choices=[('daily', 'Ежедневно'), ('weekly', 'Седмично')],
        category='Schedule',
        keywords='честота,график'
    )


# =============================================================================
# МЕТОД 3: Чрез ModelAdmin formfield_overrides (глобално за полета)
# =============================================================================

class MyModelAdmin(admin.ModelAdmin):
    """Пример: Автоматично прилагане на Select2 за определени типове полета"""
    
    formfield_overrides = {
        models.CharField: {'widget': Select2Widget},
        models.ForeignKey: {'widget': Select2Widget},
    }
    
    class Media:
        js = ('qatrack_core/js/custom_select2_init.js',)
        css = {'all': ('select2/css/select2.css',)}


# =============================================================================
# МЕТОД 4: Чрез Template JavaScript (за динамични добавки)
# =============================================================================

# В template файла добавете:
"""
{% block extrahead %}
    {{ block.super }}
    <script>
        $(document).ready(function() {
            // Добавяме Select2 класове към специфични полета
            $('#id_category').addClass('select2');
            $('#id_unit').addClass('advanced-select2')
                          .attr('data-category', 'Hardware')
                          .attr('data-keywords', 'linac,imaging');
        });
    </script>
{% endblock %}
"""


# =============================================================================
# МЕТОД 5: Глобално прилагане за цялото приложение
# =============================================================================

# Създайте base admin клас:
class BaseQATrackAdminWithSelect2(admin.ModelAdmin):
    """База админ клас със Select2 за всички наследници"""
    
    class Media:
        js = (
            'admin/js/jquery.init.js',
            'jquery/js/jquery.min.js', 
            'select2/js/select2.full.min.js',
            'qatrack_core/js/custom_select2_init.js',
        )
        css = {
            'all': ('select2/css/select2.css',),
        }


# След това всички админ класове да наследяват от него:
class TestAdmin(BaseQATrackAdminWithSelect2):
    list_display = ['name', 'category']
    # Автоматично ще има Select2 функционалност!


class UnitAdmin(BaseQATrackAdminWithSelect2):
    list_display = ['name', 'type'] 
    # И този също ще има Select2!


# =============================================================================
# МЕТОД 6: Чрез Django middleware (най-глобален подход)
# =============================================================================

# В settings.py добавете:
"""
INSTALLED_APPS = [
    # ... други apps
    'qatrack.qatrack_core',  # За достъп до static файловете
]

# Автоматично включване на Select2 във всички admin страници
ADMIN_MEDIA_STATIC_JS = [
    'qatrack_core/js/custom_select2_init.js',
]
"""


# =============================================================================
# ПРАКТИЧЕСКИ ПРИМЕРИ ЗА ВАШЕТО QA ПРИЛОЖЕНИЕ:
# =============================================================================

# За Test модела:
class TestAdminWithSelect2(admin.ModelAdmin):
    class Media:
        js = ('qatrack_core/js/custom_select2_init.js',)
    
    # Всички dropdown-ове в Test админа ще имат търсачка


# За Unit модела:  
class UnitAdminWithSelect2(admin.ModelAdmin):
    class Media:
        js = ('qatrack_core/js/custom_select2_init.js',)
        
    # Всички dropdown-ове в Unit админа ще имат търсачка


# За TestListInstance модела:
class TestListInstanceAdminWithSelect2(admin.ModelAdmin):
    class Media:
        js = ('qatrack_core/js/custom_select2_init.js',)
        
    # JavaScript ще добави CSS класове автоматично


# =============================================================================
# БОНУС: Персонализирани Select2 конфигурации
# =============================================================================

# В custom_select2_init.js можете да добавите:
"""
// За специфични модели
$('.test-model-select').select2({
    placeholder: 'Търсене на тестове...',
    minimumInputLength: 2,
    ajax: {
        url: '/api/tests/',
        processResults: function(data) {
            return { results: data };
        }
    }
});
"""