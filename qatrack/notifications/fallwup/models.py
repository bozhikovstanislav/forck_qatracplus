from django.db import models

class FollowUpTask(models.Model):
    test_list_instance = models.ForeignKey('qa.TestListInstance', on_delete=models.CASCADE)
    task_id = models.CharField(max_length=255)
    next_run = models.DateTimeField()
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"FollowUp for {self.test_list_instance} at {self.next_run}"