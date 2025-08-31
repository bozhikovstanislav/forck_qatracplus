from django.db import models

class TestCollectionInterface(models.Model):
    class Meta:
        abstract = True

    def test_list_members(self):
        raise NotImplementedError()