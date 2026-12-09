
from django.contrib import admin
from .models import Project, Task, TaskComment, TaskAttachment, TaskActivity


admin.site.register(Project)
admin.site.register(Task)
admin.site.register(TaskComment)
admin.site.register(TaskAttachment)
admin.site.register(TaskActivity)
