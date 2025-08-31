$(document).ready(function() {
    // Основна Select2 конфигурация с търсене
    $('.select2').select2({
        placeholder: "Изберете опция...",
        allowClear: true,
        width: '100%',
        minimumInputLength: 0, // Позволява търсене от първия символ
        language: {
            noResults: function() {
                return "Няма намерени резултати";
            },
            searching: function() {
                return "Търсене...";
            }
        }
    });

    // По-усъвършенствано филтриране за специфични селектори
    $('.advanced-select2').select2({
        placeholder: "Изберете или търсете...",
        allowClear: true,
        width: '100%',
        minimumInputLength: 1,
        templateResult: formatOption,
        templateSelection: formatSelection,
        matcher: customMatcher
    });

    // Персонализирано форматиране на опциите
    function formatOption(option) {
        if (!option.id) {
            return option.text;
        }
        
        var $option = $(
            '<span><strong>' + option.text + '</strong></span>'
        );
        
        // Добавете допълнителна информация от data атрибути
        if (option.element && option.element.dataset) {
            if (option.element.dataset.category) {
                $option.append('<br><small>Категория: ' + option.element.dataset.category + '</small>');
            }
            if (option.element.dataset.status) {
                $option.append('<br><small>Статус: ' + option.element.dataset.status + '</small>');
            }
        }
        
        return $option;
    }

    function formatSelection(option) {
        return option.text;
    }

    // Персонализирано филтриране
    function customMatcher(params, data) {
        // Ако няма търсене, показва всички опции
        if ($.trim(params.term) === '') {
            return data;
        }

        // Търси в текста на опцията
        if (data.text.toLowerCase().indexOf(params.term.toLowerCase()) > -1) {
            return data;
        }

        // Търси в data атрибутите
        if (data.element) {
            var element = data.element;
            if (element.dataset.category && 
                element.dataset.category.toLowerCase().indexOf(params.term.toLowerCase()) > -1) {
                return data;
            }
            if (element.dataset.keywords && 
                element.dataset.keywords.toLowerCase().indexOf(params.term.toLowerCase()) > -1) {
                return data;
            }
        }

        return null;
    }

    // Специална конфигурация за тест колекции
    function initTestCollectionSelect2() {
        $('#generic_object_id').select2({
            placeholder: "Напишете за търсене на тест колекции...",
            allowClear: true,
            width: '350px',
            minimumResultsForSearch: 1,
            minimumInputLength: 0,
            selectOnClose: false,
            closeOnSelect: true,
            language: {
                noResults: function() {
                    return "Няма намерени колекции. Опитайте с друг термин.";
                },
                searching: function() {
                    return "Търсене на колекции...";
                },
                inputTooShort: function() {
                    return "Започнете да пишете за търсене";
                }
            },
            templateResult: function(option) {
                if (!option.id) {
                    return option.text;
                }
                // Highlight the search term
                var $result = $('<span>').text(option.text);
                return $result;
            }
        });
    }

    // Експортиране на функцията за външно използване
    window.initTestCollectionSelect2 = initTestCollectionSelect2;

    // Автоматично добавяне на Select2 класове към често използвани селектори
    $(function() {
        // Добавяме select2 класове към често използвани селектори в админ панела
        $('select[name*="frequency"]').addClass('select2');
        $('select[name*="unit"]').addClass('select2');
        $('select[name*="assigned_to"]').addClass('select2');
        $('select[name*="category"]').addClass('select2');
        $('select[name*="test_type"]').addClass('select2');
        $('select[name*="status"]').addClass('select2');
        
        // За Tests collection селектор специално
        $('select[name*="tests_object"]').addClass('advanced-select2');
        $('input[name*="object_id"]').next('select').addClass('advanced-select2');
        
        // Специално за UnitTestCollection админ форми
        $('#id_tests_object_content_type').addClass('select2');
        $('#generic_object_id').addClass('advanced-select2');
    });
});