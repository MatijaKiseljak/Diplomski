from django.db import models

# Create your models here.


class EmailStatus(models.TextChoices):
    NEW = 'new', 'Novo'
    IN_PROGRESS = 'in_progress', 'U obradi'
    DONE = 'done', 'Riješeno'
    SPAM = 'spam', 'Spam'


class EmailPriority(models.TextChoices):
    LOW = 'low', 'Low'
    NORMAL = 'normal', 'Normal'
    HIGH = 'high', 'High'

class Email(models.Model):
    sender_email = models.EmailField()
    recepient_email = models.EmailField()
    subject = models.CharField(max_length=100)
    body = models.TextField()
    received_at = models.DateTimeField(blank = True, null = True)                 # vanjski timestamp
    created_at = models.DateTimeField(auto_now_add=True) # interni timestamp
    status = models.CharField(
        max_length=20,
        choices=EmailStatus.choices,
        default=EmailStatus.NEW
    )
    priority = models.CharField(
        max_length=20,
        choices=EmailPriority.choices,
        default=EmailPriority.NORMAL
    )

    def __str__(self):
        return self.subject

class EmailDraft(models.Model):
    email = models.OneToOneField ( # one-to-one relacija na mail
        Email,
        on_delete = models.CASCADE,
        null = True,
        blank = True
    )
    draft_text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True) #automatski se updatea pri svakom save()
    
    def __str__(self):
        return self.email.subject