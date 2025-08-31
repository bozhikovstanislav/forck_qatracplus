from django.db import models

class FollowUpTask(models.Model):
    TASK_TYPE_CHOICES = [
        ('followup', 'Follow-up'),
        ('report', 'Report'),
        ('fault', 'Fault Review'),
        ('scheduling', 'Scheduling'),
        ('serviceeventreview', 'Service Event Review'),
        ('serviceeventscheduling', 'Service Event Scheduling'),
        # добави още при нужда
    ]
    test_list_instance = models.ForeignKey(
        'qa.TestListInstance',
        on_delete=models.CASCADE,
        null=True, blank=True
    )
    report_schedule = models.ForeignKey(
        'reports.ReportSchedule',
        on_delete=models.CASCADE,
        null=True, blank=True
    )
    faults_review_notice = models.ForeignKey(
        'notifications.FaultsReviewNotice',
        on_delete=models.CASCADE,
        null=True, blank=True
    )
    scheduling_notice = models.ForeignKey(
        'notifications.QCSchedulingNotice',
        on_delete=models.CASCADE,
        null=True, blank=True
    )
    service_event_review_notice = models.ForeignKey(
        'notifications.ServiceEventReviewNotice',
        on_delete=models.CASCADE,
        null=True, blank=True
    )
    service_event_scheduling_notice = models.ForeignKey(
        'notifications.ServiceEventSchedulingNotice',
        on_delete=models.CASCADE,
        null=True, blank=True
    )
    task_id = models.CharField(max_length=255)
    next_run = models.DateTimeField()
    task_type = models.CharField(max_length=32, choices=TASK_TYPE_CHOICES)
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True)

    def __str__(self):
        obj = (
                self.test_list_instance or
                self.report_schedule or
                self.faults_review_notice or
                self.scheduling_notice or
                self.service_event_review_notice or
                self.service_event_scheduling_notice

        )
        if obj:
            return f"{self.get_task_type_display()} for {obj} at {self.next_run}"
        else:
            return f"{self.get_task_type_display()} (no linked object) at {self.next_run}"