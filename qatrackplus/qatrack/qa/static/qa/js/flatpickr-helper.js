window.FlatpickrHelper = (function () {
    function formatDateISO(date) {
        const yyyy = date.getFullYear();
        const mm = String(date.getMonth() + 1).padStart(2, '0');
        const dd = String(date.getDate()).padStart(2, '0');
        return `${yyyy}-${mm}-${dd}`;
    }

    function setAutoDate(inputSelector, offsetInMonths = 1) {
        const input = document.querySelector(inputSelector);
        if (!input || !input._flatpickr) return false;

        const picker = input._flatpickr;
        const today = new Date();
        today.setMonth(today.getMonth() + offsetInMonths);
        picker.setDate(today, true);
        input.value = formatDateISO(today);
        input.dispatchEvent(new Event("input", { bubbles: true }));
        input.dispatchEvent(new Event("change", { bubbles: true }));
        return true;
    }

    function lockFlatpickr(inputSelector) {
        const input = document.querySelector(inputSelector);
        if (!input || !input._flatpickr) return;

        const picker = input._flatpickr;
        input.setAttribute("readonly", "readonly");
        picker.open = () => {};
        picker.toggle = () => {};
        picker.set("clickOpens", false);
        picker.config.clickOpens = false;
        picker.input.disabled = true;
        picker.input.style.pointerEvents = "none";
        picker.input.style.cursor = "not-allowed";
    }

    function validateFlatpickrOnSubmit(formSelector, inputSelector) {
        const form = document.querySelector(formSelector);
        const input = document.querySelector(inputSelector);
        if (!form || !input || !input._flatpickr) return;

        form.addEventListener("submit", (e) => {
            const picker = input._flatpickr;
            const selectedDate = picker.selectedDates[0];
            if (!selectedDate) {
                e.preventDefault();
                alert("❗ Моля, изберете дата.");
                return;
            }

            const iso = formatDateISO(selectedDate);
            input.value = iso;
            input.setAttribute("value", iso);
            input.dispatchEvent(new Event("input", { bubbles: true }));
            input.dispatchEvent(new Event("change", { bubbles: true }));
        });
    }

    return {
        setAutoDate,
        lockFlatpickr,
        validateFlatpickrOnSubmit,
    };
})();
