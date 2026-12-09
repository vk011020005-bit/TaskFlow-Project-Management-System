
from django.urls import path
from . import views

urlpatterns = [
    path('', views.project_list, name='project_list'),

    path('create/', views.create_project, name='create_project'),

    path('edit/<int:project_id>/', views.edit_project, name='edit_project'),

    path('delete/<int:project_id>/', views.delete_project, name='delete_project'),

    path('detail/<int:project_id>/', views.project_detail, name='project_detail'),

    path(
        'progress-report/<int:project_id>/',
        views.project_progress_report,
        name='project_progress_report'
    ),

    path(
        'download-report/<int:project_id>/',
        views.download_project_report,
        name='download_project_report'
    ),

    path(
        'download-all-projects-report/',
        views.download_all_projects_report,
        name='download_all_projects_report'
    ),

    path(
        'user-wise-task-report/',
        views.user_wise_task_report,
        name='user_wise_task_report'
    ),

    path(
        'user-performance-report/',
        views.user_performance_report,
        name='user_performance_report'
    ),

    path(
        'download-user-performance-report/',
        views.download_user_performance_report,
        name='download_user_performance_report'
    ),

    path('tasks/', views.task_list, name='task_list'),

    path('tasks/create/', views.create_task, name='create_task'),

    path('tasks/edit/<int:task_id>/', views.edit_task, name='edit_task'),

    path('tasks/delete/<int:task_id>/', views.delete_task, name='delete_task'),

    path('tasks/detail/<int:task_id>/', views.task_detail, name='task_detail'),

    path('notifications/', views.notification_list, name='notification_list'),

    path(
        'notifications/<int:notification_id>/open/',
        views.open_notification,
        name='open_notification'
    ),

    path(
        'notifications/mark-all-read/',
        views.mark_all_notifications_read,
        name='mark_all_notifications_read'
    ),

    path(
        'notifications/delete/<int:notification_id>/',
        views.delete_notification,
        name='delete_notification'
    ),
]
