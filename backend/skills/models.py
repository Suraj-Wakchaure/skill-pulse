from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=100, unique = True)
    description =  models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Categories"
    
    def __str__(self):
        return self.name


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null = True,
        blank=True,
        related_name = 'skills'
    )

    def __str__(self):
        return self.name