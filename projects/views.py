
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.core.mail import send_mail
from django.conf import settings
from django.http import HttpResponse
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from .permissions import role_required

from .models import (
    Project,
    Task,
    TaskComment,
    TaskAttachment,
    TaskActivity,
    TaskNotification
)

User = get_user_model()


def create_task_activity(task, user, action, description):
    TaskActivity.objects.create(
        task=task,
        user=user,
        action=action,
        description=description
    )


@login_required(login_url='login')
def project_list(request):
    search_query = request.GET.get('search', '')
    if request.user.is_superuser or getattr(request.user, 'role', None) in ['ADMIN', 'PROJECT_MANAGER']:
        projects = Project.objects.all()
    else:
        projects = Project.objects.filter(
            tasks__assigned_to=request.user
        ).distinct()

    if search_query:
        projects = projects.filter(name__icontains=search_query)

    for project in projects:
        if request.user.is_superuser or getattr(request.user, 'role', None) in ['ADMIN', 'PROJECT_MANAGER']:
            project_tasks = project.tasks.all()
        else:
            project_tasks = project.tasks.filter(assigned_to=request.user)
        total_tasks = project_tasks.count()
        completed_tasks = project_tasks.filter(status='COMPLETED').count()
        pending_tasks = project_tasks.filter(status='PENDING').count()
        in_progress_tasks = project_tasks.filter(status='IN_PROGRESS').count()

        progress = round(
            (completed_tasks / total_tasks) * 100
        ) if total_tasks > 0 else 0

        project.total_tasks = total_tasks
        project.completed_tasks = completed_tasks
        project.pending_tasks = pending_tasks
        project.in_progress_tasks = in_progress_tasks
        project.progress = progress

    unread_count = TaskNotification.objects.filter(
        recipient=request.user,
        is_read=False
    ).count()

    return render(request, 'projects/project_list.html', {
        'projects': projects,
        'search_query': search_query,
        'unread_count': unread_count
    })


@login_required(login_url='login')
@role_required('ADMIN', 'PROJECT_MANAGER')
def create_project(request):
    if request.method == 'POST':
        Project.objects.create(
            name=request.POST.get('name'),
            description=request.POST.get('description'),
            start_date=request.POST.get('start_date'),
            due_date=request.POST.get('due_date'),
            status=request.POST.get('status'),
            created_by=request.user
        )
        return redirect('project_list')

    return render(request, 'projects/create_project.html')


@login_required(login_url='login')
@role_required('ADMIN', 'PROJECT_MANAGER')
def edit_project(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if request.method == 'POST':
        project.name = request.POST.get('name')
        project.description = request.POST.get('description')
        project.start_date = request.POST.get('start_date')
        project.due_date = request.POST.get('due_date')
        project.status = request.POST.get('status')
        project.save()
        return redirect('project_list')

    return render(request, 'projects/edit_project.html', {
        'project': project
    })


@login_required(login_url='login')
@role_required('ADMIN', 'PROJECT_MANAGER')
def delete_project(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if request.method == 'POST':
        project.delete()
        return redirect('project_list')

    return render(request, 'projects/delete_project.html', {
        'project': project
    })


@login_required(login_url='login')
def task_list(request):
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    priority_filter = request.GET.get('priority', '')
    sort_by = request.GET.get('sort', 'newest')

    if request.user.is_superuser or getattr(request.user, 'role', None) in ['ADMIN', 'PROJECT_MANAGER']:
        tasks = Task.objects.all()
    else:
        tasks = Task.objects.filter(assigned_to=request.user)

    if search_query:
        tasks = tasks.filter(title__icontains=search_query)

    if status_filter:
        tasks = tasks.filter(status=status_filter)

    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)

    if sort_by == 'newest':
        tasks = tasks.order_by('-created_at')

    elif sort_by == 'oldest':
        tasks = tasks.order_by('created_at')

    elif sort_by == 'due_date':
        tasks = tasks.order_by('due_date')

    elif sort_by == 'priority':
        priority_order = {
            'HIGH': 0,
            'MEDIUM': 1,
            'LOW': 2
        }

        tasks = sorted(
            tasks,
            key=lambda task: priority_order.get(task.priority, 3)
        )

    else:
        tasks = tasks.order_by('-created_at')
        sort_by = 'newest'

    paginator = Paginator(tasks, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    unread_count = TaskNotification.objects.filter(
        recipient=request.user,
        is_read=False
    ).count()

    return render(request, 'projects/task_list.html', {
        'tasks': page_obj,
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'sort_by': sort_by,
        'unread_count': unread_count
    })


@login_required(login_url='login')
@role_required('ADMIN', 'PROJECT_MANAGER')
def create_task(request):
    projects = Project.objects.order_by('name')
    users = User.objects.filter(is_active=True).order_by('username')

    if request.method == 'POST':
        assigned_user = get_object_or_404(
            User,
            id=request.POST.get('assigned_to'),
            is_active=True
        )

        project = get_object_or_404(
            Project,
            id=request.POST.get('project')
        )

        task = Task.objects.create(
            title=request.POST.get('title'),
            description=request.POST.get('description'),
            project=project,
            assigned_to=assigned_user,
            due_date=request.POST.get('due_date'),
            status=request.POST.get('status'),
            priority=request.POST.get('priority', 'MEDIUM')
        )

        create_task_activity(
            task,
            request.user,
            'TASK_CREATED',
            f'Task "{task.title}" was created.'
        )

        TaskNotification.objects.create(
            recipient=assigned_user,
            task=task,
            message=f'New task "{task.title}" has been assigned to you.'
        )

        if assigned_user.email:
            subject = f'New Task Assigned: {task.title}'

            message = f"""
Hello {assigned_user.username},

A new task has been assigned to you.

Task Title: {task.title}
Description: {task.description}
Project: {project.name}
Assigned By: {request.user.username}
Due Date: {task.due_date}
Priority: {task.get_priority_display()}

Please log in to TaskFlow to view your task.

Regards,
TaskFlow Team
"""

            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [assigned_user.email],
                fail_silently=False
            )

        return redirect('task_list')

    return render(request, 'projects/create_task.html', {
        'projects': projects,
        'users': users
    })


@login_required(login_url='login')
@role_required('ADMIN', 'PROJECT_MANAGER')
def edit_task(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    if request.user.is_superuser or getattr(request.user, 'role', None) in ['ADMIN', 'PROJECT_MANAGER']:
        projects = Project.objects.all()
    else:
        projects = Project.objects.filter(
            tasks__assigned_to=request.user
        ).distinct()

    if request.method == 'POST':
        old_status = task.status
        old_priority = task.priority

        task.title = request.POST.get('title')
        task.description = request.POST.get('description')
        task.project_id = request.POST.get('project')
        task.due_date = request.POST.get('due_date')
        task.status = request.POST.get('status')
        task.priority = request.POST.get('priority', 'MEDIUM')
        task.save()

        if old_status != task.status:
            create_task_activity(
                task,
                request.user,
                'STATUS_CHANGED',
                f'Status changed from {old_status} to {task.status}.'
            )

        if old_priority != task.priority:
            create_task_activity(
                task,
                request.user,
                'PRIORITY_CHANGED',
                f'Priority changed from {old_priority} to {task.priority}.'
            )

        create_task_activity(
            task,
            request.user,
            'TASK_UPDATED',
            f'Task "{task.title}" was updated.'
        )

        return redirect('task_list')

    return render(request, 'projects/edit_task.html', {
        'task': task,
        'projects': projects
    })


@login_required(login_url='login')
@role_required('ADMIN', 'PROJECT_MANAGER')
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id)

    if request.method == 'POST':
        task.delete()
        return redirect('task_list')

    return render(request, 'projects/delete_task.html', {
        'task': task
    })


@login_required(login_url='login')
def task_detail(request, task_id):
    if request.user.is_superuser or getattr(request.user, 'role', None) in ['ADMIN', 'PROJECT_MANAGER']:
        task = get_object_or_404(Task, id=task_id)
    else:
        task = get_object_or_404(
            Task,
            id=task_id,
            assigned_to=request.user
        )

    if request.method == 'POST':

        if 'upload_attachment' in request.POST:
            uploaded_file = request.FILES.get('file')

            if uploaded_file:
                attachment = TaskAttachment.objects.create(
                    task=task,
                    uploaded_by=request.user,
                    file=uploaded_file
                )

                create_task_activity(
                    task,
                    request.user,
                    'FILE_UPLOADED',
                    f'File "{attachment.file.name}" was uploaded.'
                )

        else:
            comment_text = request.POST.get('comment', '').strip()

            if comment_text:
                TaskComment.objects.create(
                    task=task,
                    user=request.user,
                    comment=comment_text
                )

                create_task_activity(
                    task,
                    request.user,
                    'COMMENT_ADDED',
                    'A new comment was added.'
                )

        return redirect('task_detail', task_id=task.id)

    comments = task.comments.select_related('user').order_by('-created_at')
    attachments = task.attachments.select_related('uploaded_by').order_by('-uploaded_at')
    activities = task.activities.select_related('user').order_by('-created_at')

    return render(request, 'projects/task_detail.html', {
        'task': task,
        'comments': comments,
        'attachments': attachments,
        'activities': activities
    })


@login_required(login_url='login')
def project_detail(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if request.user.is_superuser or getattr(request.user, 'role', None) in ['ADMIN', 'PROJECT_MANAGER']:
        tasks = project.tasks.all()
    else:
        tasks = project.tasks.filter(assigned_to=request.user)

    total_tasks = tasks.count()
    completed_tasks = tasks.filter(status='COMPLETED').count()
    pending_tasks = tasks.filter(status='PENDING').count()
    in_progress_tasks = tasks.filter(status='IN_PROGRESS').count()

    progress = round(
        (completed_tasks / total_tasks) * 100
    ) if total_tasks > 0 else 0

    return render(request, 'projects/project_detail.html', {
        'project': project,
        'tasks': tasks,
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'pending_tasks': pending_tasks,
        'in_progress_tasks': in_progress_tasks,
        'progress': progress
    })


# NOTIFICATION VIEWS

@login_required(login_url='login')
def notification_list(request):

    notifications = TaskNotification.objects.filter(
        recipient=request.user
    ).select_related('task').order_by('-created_at')

    unread_notifications = notifications.filter(
        is_read=False
    )

    read_notifications = notifications.filter(
        is_read=True
    )

    unread_count = unread_notifications.count()

    context = {
        'notifications': notifications,
        'unread_notifications': unread_notifications,
        'read_notifications': read_notifications,
        'unread_count': unread_count
    }

    return render(
        request,
        'projects/notification_list.html',
        context
    )


@login_required(login_url='login')
def open_notification(request, notification_id):
    notification = get_object_or_404(
        TaskNotification,
        id=notification_id,
        recipient=request.user
    )

    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=['is_read'])

    return redirect('task_detail', task_id=notification.task_id)


@login_required(login_url='login')
@require_POST
def mark_all_notifications_read(request):
    TaskNotification.objects.filter(
        recipient=request.user,
        is_read=False
    ).update(is_read=True)

    return redirect('notification_list')


@login_required(login_url='login')
@require_POST
def delete_notification(request, notification_id):
    notification = get_object_or_404(
        TaskNotification,
        id=notification_id,
        recipient=request.user
    )

    notification.delete()

    return redirect('notification_list')


@login_required(login_url='login')
@role_required('ADMIN', 'PROJECT_MANAGER')
def project_progress_report(request, project_id):

    project = get_object_or_404(Project, id=project_id)

    tasks = project.tasks.all().select_related('assigned_to')

    total_tasks = tasks.count()
    completed_tasks = tasks.filter(status='COMPLETED').count()
    pending_tasks = tasks.filter(status='PENDING').count()
    in_progress_tasks = tasks.filter(status='IN_PROGRESS').count()

    progress = round(
        (completed_tasks / total_tasks) * 100
    ) if total_tasks > 0 else 0

    context = {
        'project': project,
        'tasks': tasks,
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'pending_tasks': pending_tasks,
        'in_progress_tasks': in_progress_tasks,
        'progress': progress,
    }

    return render(
        request,
        'projects/project_progress_report.html',
        context
    )


@login_required(login_url='login')
@role_required('ADMIN', 'PROJECT_MANAGER')
def download_project_report(request, project_id):

    project = get_object_or_404(Project, id=project_id)

    tasks = project.tasks.select_related(
        'assigned_to'
    ).order_by('created_at')

    total_tasks = tasks.count()
    completed_tasks = tasks.filter(status='COMPLETED').count()
    pending_tasks = tasks.filter(status='PENDING').count()
    in_progress_tasks = tasks.filter(status='IN_PROGRESS').count()

    progress = round(
        (completed_tasks / total_tasks) * 100
    ) if total_tasks > 0 else 0

    response = HttpResponse(content_type='application/pdf')

    response['Content-Disposition'] = (
        f'attachment; filename="Project_Report_{project.id}.pdf"'
    )

    document = SimpleDocTemplate(
        response,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=35,
        bottomMargin=35
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph('TaskFlow - Project Progress Report', styles['Title'])
    )

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph(
            f'<b>Project Name:</b> {escape(str(project.name))}',
            styles['Normal']
        )
    )

    elements.append(Spacer(1, 8))

    elements.append(
        Paragraph(
            f'<b>Description:</b> {escape(str(project.description or "No description"))}',
            styles['Normal']
        )
    )

    elements.append(Spacer(1, 8))

    elements.append(
        Paragraph(
            f'<b>Project Status:</b> {escape(str(project.get_status_display()))}',
            styles['Normal']
        )
    )

    elements.append(Spacer(1, 20))

    summary_data = [
        ['Project Statistics', 'Count'],
        ['Total Tasks', total_tasks],
        ['Completed Tasks', completed_tasks],
        ['Pending Tasks', pending_tasks],
        ['In Progress Tasks', in_progress_tasks],
        ['Overall Progress', f'{progress}%']
    ]

    summary_table = Table(
        summary_data,
        colWidths=[300, 150]
    )

    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 8),
        ('ALIGN', (1, 1), (1, -1), 'CENTER'),
    ]))

    elements.append(summary_table)
    elements.append(Spacer(1, 25))

    elements.append(
        Paragraph('Task Details', styles['Heading2'])
    )

    elements.append(Spacer(1, 10))

    task_data = [
        ['Task', 'Assigned To', 'Status', 'Priority', 'Due Date']
    ]

    for task in tasks:
        task_data.append([
            Paragraph(escape(str(task.title)), styles['BodyText']),
            Paragraph(
                escape(str(
                    task.assigned_to.username
                    if task.assigned_to else 'Not Assigned'
                )),
                styles['BodyText']
            ),
            task.get_status_display(),
            task.get_priority_display(),
            str(task.due_date or 'Not Set')
        ])

    task_table = Table(
        task_data,
        colWidths=[115, 100, 85, 65, 85],
        repeatRows=1
    )

    task_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))

    elements.append(task_table)

    document.build(elements)

    return response


@login_required(login_url='login')
@role_required('ADMIN', 'PROJECT_MANAGER')
def download_all_projects_report(request):

    if request.user.is_superuser or getattr(request.user, 'role', None) in ['ADMIN', 'PROJECT_MANAGER']:
        projects = Project.objects.all()
    else:
        projects = Project.objects.filter(
            tasks__assigned_to=request.user
        ).distinct().order_by('id')
    all_tasks = Task.objects.all()

    total_projects = projects.count()
    total_tasks = all_tasks.count()
    completed_tasks = all_tasks.filter(status='COMPLETED').count()
    pending_tasks = all_tasks.filter(status='PENDING').count()
    in_progress_tasks = all_tasks.filter(status='IN_PROGRESS').count()

    response = HttpResponse(content_type='application/pdf')

    response['Content-Disposition'] = (
        'attachment; filename="TaskFlow_All_Projects_Report.pdf"'
    )

    document = SimpleDocTemplate(
        response,
        pagesize=A4,
        rightMargin=30,
        leftMargin=30,
        topMargin=35,
        bottomMargin=35
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph(
            'TaskFlow - All Projects Report',
            styles['Title']
        )
    )

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph(
            f'<b>Total Projects:</b> {total_projects}',
            styles['Normal']
        )
    )

    elements.append(Spacer(1, 15))

    summary_data = [
        ['Task Statistics', 'Count'],
        ['Total Tasks', total_tasks],
        ['Completed Tasks', completed_tasks],
        ['Pending Tasks', pending_tasks],
        ['In Progress Tasks', in_progress_tasks],
    ]

    summary_table = Table(
        summary_data,
        colWidths=[300, 150]
    )

    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))

    elements.append(summary_table)
    elements.append(Spacer(1, 25))

    elements.append(
        Paragraph('Projects Details', styles['Heading2'])
    )

    elements.append(Spacer(1, 10))

    project_data = [
        ['Project Name', 'Status', 'Total Tasks', 'Completed', 'Progress']
    ]

    for project in projects:

        project_tasks = project.tasks.all()

        project_total = project_tasks.count()

        project_completed = project_tasks.filter(
            status='COMPLETED'
        ).count()

        project_progress = round(
            (project_completed / project_total) * 100
        ) if project_total > 0 else 0

        project_data.append([
            Paragraph(
                escape(str(project.name)),
                styles['BodyText']
            ),
            project.get_status_display(),
            str(project_total),
            str(project_completed),
            f'{project_progress}%'
        ])

    project_table = Table(
        project_data,
        colWidths=[145, 90, 65, 75, 65],
        repeatRows=1
    )

    project_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))

    elements.append(project_table)

    document.build(elements)

    return response


@login_required(login_url='login')
@role_required('ADMIN', 'PROJECT_MANAGER')
def user_wise_task_report(request):

    if not (
        request.user.is_superuser
        or getattr(request.user, 'role', None) == 'ADMIN'
    ):
        return redirect('dashboard')

    users = User.objects.filter(
        is_active=True
    ).order_by('username')

    user_reports = []

    for user in users:

        user_tasks = Task.objects.filter(
            assigned_to=user
        )

        total_tasks = user_tasks.count()
        completed_tasks = user_tasks.filter(status='COMPLETED').count()
        pending_tasks = user_tasks.filter(status='PENDING').count()
        in_progress_tasks = user_tasks.filter(status='IN_PROGRESS').count()

        progress = round(
            (completed_tasks / total_tasks) * 100
        ) if total_tasks > 0 else 0

        user_reports.append({
            'user': user,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'pending_tasks': pending_tasks,
            'in_progress_tasks': in_progress_tasks,
            'progress': progress,
        })

    context = {
        'user_reports': user_reports,
        'total_users': len(user_reports),
    }

    return render(
        request,
        'projects/user_wise_task_report.html',
        context
    )


@login_required(login_url='login')
@role_required('ADMIN', 'PROJECT_MANAGER')
def user_performance_report(request):

    if not (
        request.user.is_superuser
        or getattr(request.user, 'role', None) == 'ADMIN'
    ):
        return redirect('dashboard')

    users = User.objects.filter(
        is_active=True
    ).order_by('username')

    user_reports = []

    for user in users:

        user_tasks = Task.objects.filter(
            assigned_to=user
        )

        total_tasks = user_tasks.count()
        completed_tasks = user_tasks.filter(status='COMPLETED').count()
        pending_tasks = user_tasks.filter(status='PENDING').count()
        in_progress_tasks = user_tasks.filter(status='IN_PROGRESS').count()

        progress = round(
            (completed_tasks / total_tasks) * 100
        ) if total_tasks > 0 else 0

        user_reports.append({
            'user': user,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'pending_tasks': pending_tasks,
            'in_progress_tasks': in_progress_tasks,
            'progress': progress,
        })

    best_performer = max(
        user_reports,
        key=lambda report: (
            report['progress'],
            report['completed_tasks']
        ),
        default=None
    )

    context = {
        'user_reports': user_reports,
        'total_users': len(user_reports),
        'best_performer': best_performer,
    }

    return render(
        request,
        'projects/user_performance_report.html',
        context
    )


@login_required(login_url='login')
@role_required('ADMIN', 'PROJECT_MANAGER')
def download_user_performance_report(request):

    if not (
        request.user.is_superuser
        or getattr(request.user, 'role', None) == 'ADMIN'
    ):
        return redirect('dashboard')

    users = User.objects.filter(
        is_active=True
    ).order_by('username')

    user_reports = []

    for user in users:

        user_tasks = Task.objects.filter(
            assigned_to=user
        )

        total_tasks = user_tasks.count()
        completed_tasks = user_tasks.filter(status='COMPLETED').count()
        pending_tasks = user_tasks.filter(status='PENDING').count()
        in_progress_tasks = user_tasks.filter(status='IN_PROGRESS').count()

        progress = round(
            (completed_tasks / total_tasks) * 100
        ) if total_tasks > 0 else 0

        user_reports.append({
            'username': user.username,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'pending_tasks': pending_tasks,
            'in_progress_tasks': in_progress_tasks,
            'progress': progress,
        })

    best_performer = max(
        user_reports,
        key=lambda report: (
            report['progress'],
            report['completed_tasks']
        ),
        default=None
    )

    response = HttpResponse(content_type='application/pdf')

    response['Content-Disposition'] = (
        'attachment; filename="TaskFlow_User_Performance_Report.pdf"'
    )

    document = SimpleDocTemplate(
        response,
        pagesize=A4,
        rightMargin=30,
        leftMargin=30,
        topMargin=35,
        bottomMargin=35
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph(
            'TaskFlow - User Performance Report',
            styles['Title']
        )
    )

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph(
            f'<b>Total Active Users:</b> {len(user_reports)}',
            styles['Normal']
        )
    )

    elements.append(Spacer(1, 10))

    if best_performer:
        elements.append(
            Paragraph(
                f'<b>Best Performing User:</b> '
                f'{escape(best_performer["username"])}',
                styles['Normal']
            )
        )

        elements.append(
            Paragraph(
                f'<b>Completed Tasks:</b> '
                f'{best_performer["completed_tasks"]}',
                styles['Normal']
            )
        )

        elements.append(
            Paragraph(
                f'<b>Completion Rate:</b> '
                f'{best_performer["progress"]}%',
                styles['Normal']
            )
        )

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph(
            'User Performance Details',
            styles['Heading2']
        )
    )

    elements.append(Spacer(1, 10))

    table_data = [
        [
            'Username',
            'Total',
            'Completed',
            'Pending',
            'In Progress',
            'Performance'
        ]
    ]

    for report in user_reports:
        table_data.append([
            Paragraph(
                escape(report['username']),
                styles['BodyText']
            ),
            str(report['total_tasks']),
            str(report['completed_tasks']),
            str(report['pending_tasks']),
            str(report['in_progress_tasks']),
            f'{report["progress"]}%'
        ])

    performance_table = Table(
        table_data,
        colWidths=[105, 45, 65, 55, 75, 65],
        repeatRows=1
    )

    performance_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('ALIGN', (1, 1), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))

    elements.append(performance_table)

    document.build(elements)

    return response












