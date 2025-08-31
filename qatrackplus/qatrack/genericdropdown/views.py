from django.http import HttpResponse
from django.contrib.contenttypes.models import ContentType


def updateCombo(request, id):
    model_class = ContentType.objects.get(id=id).model_class()

    queryset = model_class.objects.all()

    # Подреждаме по 'name', ако няма зададено ordering и има поле 'name'
    if (not model_class._meta.ordering and
        'name' in [f.name for f in model_class._meta.fields] and
        model_class._meta.get_field("name").concrete):
        queryset = queryset.order_by("name")

    # Сглобяване на <option> елементите с име вместо само pk
    options = ["<option value=''>---------</option>"]
    for obj in queryset:
        # Опитваме се да покажем името, ако има такова поле
        if hasattr(obj, 'name'):
            display_text = f"{obj.name}"
        else:
            display_text = str(obj)
        options.append(f"<option value='{obj.pk}'>{display_text}</option>")

    html = "\n".join(options)

    return HttpResponse(html, content_type="text/html")