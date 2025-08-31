// Пример: Забранява изпълнението на JS за inlines
// window.addEventListener("DOMContentLoaded", function() {
//     // Изключи всички django formset init функции
//     if (window.django && django.jQuery && django.jQuery.fn && django.jQuery.fn.formset) {
//         django.jQuery.fn.formset = function() { return this; };
//     }
//     // Или махни конкретен event listener ако знаеш името/класа на контейнера
// });
