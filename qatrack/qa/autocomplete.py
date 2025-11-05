from dal import autocomplete
from django.db.models import Q
from qatrack.qa.models import Test, TestList


class TestAutocomplete(autocomplete.Select2QuerySetView):
    """Autocomplete view for Test model"""

    def get_queryset(self):
        # Only show tests if user is authenticated
        if not self.request.user.is_authenticated:
            return Test.objects.none()

        qs = Test.objects.all()

        if self.q:
            qs = qs.filter(
                Q(name__icontains=self.q) |
                Q(slug__icontains=self.q) |
                Q(display_name__icontains=self.q)
            )

        return qs.order_by('name')

    def get_result_label(self, item):
        """Customize the label shown in the dropdown"""
        if item.display_name:
            return f"{item.display_name} ({item.slug})"
        return f"{item.name} ({item.slug})"


class TestListAutocomplete(autocomplete.Select2QuerySetView):
    """Autocomplete view for TestList model"""

    def get_queryset(self):
        # Only show test lists if user is authenticated
        if not self.request.user.is_authenticated:
            return TestList.objects.none()

        qs = TestList.objects.all()

        if self.q:
            qs = qs.filter(
                Q(name__icontains=self.q) |
                Q(slug__icontains=self.q) |
                Q(description__icontains=self.q)
            )

        return qs.order_by('name')

    def get_result_label(self, item):
        """Customize the label shown in the dropdown"""
        return f"{item.name} ({item.slug})"
