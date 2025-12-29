from django.db import models

# Create your models here.

class EmailDraft(models.Model):
    sender_email = models.EmailField()
    title = models.CharField(max_length=100)
    content = models.TextField()
    response = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)