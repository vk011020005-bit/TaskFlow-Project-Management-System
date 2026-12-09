
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.contrib import messages
from django.utils import timezone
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

from projects.models import Project, Task, TaskActivity, TaskNotification

User = get_user_model()


def is_admin(user):
    return user.is_authenticated and (
        user.is_superuser or user.role == 'ADMIN'
    )


def home(request):
    return render(request, 'accounts/home.html')


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not username:
            messages.error(request, 'Username is required.')

        elif not email:
            messages.error(request, 'Email is required.')

        elif not password:
            messages.error(request, 'Password is required.')

        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')

        elif User.objects.filter(email__iexact=email).exists():
            messages.error(request, 'Email already exists.')

        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')

        else:
            try:
                validate_password(password)

                User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )

                messages.success(request, 'Registration successful!')
                return redirect('login')

            except ValidationError as error:
                for message in error.messages:
                    messages.error(request, message)

    return render(request, 'accounts/register.html')


def user_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'accounts/login.html')


def user_logout(request):
    logout(request)
    return redirect('home')


@login_required(login_url='login')
def dashboard(request):

    today = timezone.localdate()
    three_days_later = today + timezone.timedelta(days=3)

    if (
        request.user.is_superuser
        or getattr(request.user, 'role', None) in [
            'ADMIN', 'PROJECT_MANAGER'
        ]
    ):
        projects = Project.objects.all()
        tasks = Task.objects.all()

        recent_activities = TaskActivity.objects.select_related(
            'task', 'user'
        ).order_by('-created_at')[:10]

    else:
        tasks = Task.objects.filter(assigned_to=request.user)

        projects = Project.objects.filter(
            tasks__assigned_to=request.user
        ).distinct()

        recent_activities = TaskActivity.objects.filter(
            task__assigned_to=request.user
        ).select_related(
            'task', 'user'
        ).order_by('-created_at')[:10]

    total_projects = projects.count()

    completed_projects = projects.filter(
        status='COMPLETED'
    ).count()

    ongoing_projects = projects.filter(
        status='IN_PROGRESS'
    ).count()

    planning_projects = projects.filter(
        status='PLANNING'
    ).count()

    overall_progress = round(
        (completed_projects / total_projects) * 100
    ) if total_projects > 0 else 0

    total_tasks = tasks.count()

    pending_tasks = tasks.filter(
        status='PENDING'
    ).count()

    in_progress_tasks = tasks.filter(
        status='IN_PROGRESS'
    ).count()

    completed_tasks = tasks.filter(
        status='COMPLETED'
    ).count()

    overdue_tasks = tasks.filter(
        due_date__lt=today
    ).exclude(status='COMPLETED')

    todays_tasks = tasks.filter(
        due_date=today
    ).exclude(status='COMPLETED')

    upcoming_tasks = tasks.filter(
        due_date__gt=today
    ).exclude(status='COMPLETED')

    deadline_soon_tasks = tasks.filter(
        due_date__gt=today,
        due_date__lte=three_days_later
    ).exclude(
        status='COMPLETED'
    ).order_by('due_date')

    unread_notifications_count = TaskNotification.objects.filter(
        recipient=request.user,
        is_read=False
    ).count()

    context = {
        'total_projects': total_projects,
        'completed_projects': completed_projects,
        'ongoing_projects': ongoing_projects,
        'planning_projects': planning_projects,
        'overall_progress': overall_progress,
        'total_tasks': total_tasks,
        'pending_tasks': pending_tasks,
        'in_progress_tasks': in_progress_tasks,
        'completed_tasks': completed_tasks,
        'overdue_tasks': overdue_tasks,
        'todays_tasks': todays_tasks,
        'upcoming_tasks': upcoming_tasks,
        'deadline_soon_tasks': deadline_soon_tasks,
        'recent_activities': recent_activities,
        'unread_notifications_count': unread_notifications_count,
    }

    return render(request, 'accounts/dashboard.html', context)


@login_required(login_url='login')
def download_dashboard_report(request):

    # Only Admin and Project Manager can download this report
    if not (
        request.user.is_superuser
        or getattr(request.user, 'role', None) in [
            'ADMIN', 'PROJECT_MANAGER'
        ]
    ):
        messages.error(
            request,
            'You do not have permission to download this report.'
        )
        return redirect('dashboard')

    total_projects = Project.objects.count()

    completed_projects = Project.objects.filter(
        status='COMPLETED'
    ).count()

    ongoing_projects = Project.objects.filter(
        status='IN_PROGRESS'
    ).count()

    planning_projects = Project.objects.filter(
        status='PLANNING'
    ).count()

    overall_progress = round(
        (completed_projects / total_projects) * 100
    ) if total_projects > 0 else 0

    total_tasks = Task.objects.count()

    pending_tasks = Task.objects.filter(
        status='PENDING'
    ).count()

    in_progress_tasks = Task.objects.filter(
        status='IN_PROGRESS'
    ).count()

    completed_tasks = Task.objects.filter(
        status='COMPLETED'
    ).count()

    recent_activities = TaskActivity.objects.select_related(
        'task', 'user'
    ).order_by('-created_at')[:10]

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        'attachment; filename="TaskFlow_Dashboard_Report.pdf"'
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
        Paragraph('TaskFlow - Dashboard Report', styles['Title'])
    )
    elements.append(Spacer(1, 10))

    elements.append(
        Paragraph(
            f'<b>Generated For:</b> {escape(request.user.username)}',
            styles['Normal']
        )
    )

    elements.append(
        Paragraph(
            f'<b>Generated On:</b> {timezone.localtime().strftime("%d-%m-%Y %I:%M %p")}',
            styles['Normal']
        )
    )

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph('Project Statistics', styles['Heading2'])
    )
    elements.append(Spacer(1, 8))

    project_data = [
        ['Project Statistic', 'Count'],
        ['Total Projects', str(total_projects)],
        ['Completed Projects', str(completed_projects)],
        ['Ongoing Projects', str(ongoing_projects)],
        ['Planning Projects', str(planning_projects)],
        ['Overall Project Progress', f'{overall_progress}%'],
    ]

    project_table = Table(
        project_data,
        colWidths=[300, 150]
    )

    project_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#263b80')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))

    elements.append(project_table)
    elements.append(Spacer(1, 22))

    elements.append(
        Paragraph('Task Statistics', styles['Heading2'])
    )
    elements.append(Spacer(1, 8))

    task_data = [
        ['Task Statistic', 'Count'],
        ['Total Tasks', str(total_tasks)],
        ['Completed Tasks', str(completed_tasks)],
        ['Pending Tasks', str(pending_tasks)],
        ['In Progress Tasks', str(in_progress_tasks)],
    ]

    task_table = Table(
        task_data,
        colWidths=[300, 150]
    )

    task_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#263b80')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))

    elements.append(task_table)
    elements.append(Spacer(1, 22))

    elements.append(
        Paragraph('Recent Activities', styles['Heading2'])
    )
    elements.append(Spacer(1, 8))

    activity_data = [
        ['User', 'Task', 'Activity', 'Date']
    ]

    for activity in recent_activities:
        activity_data.append([
            Paragraph(
                escape(str(activity.user.username)),
                styles['BodyText']
            ),
            Paragraph(
                escape(str(activity.task.title)),
                styles['BodyText']
            ),
            Paragraph(
                escape(str(activity.description)),
                styles['BodyText']
            ),
            activity.created_at.strftime('%d-%m-%Y'),
        ])

    if len(activity_data) == 1:
        activity_data.append([
            '-', '-', 'No recent activities available', '-'
        ])

    activity_table = Table(
        activity_data,
        colWidths=[75, 105, 220, 85],
        repeatRows=1
    )

    activity_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#263b80')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))

    elements.append(activity_table)

    document.build(elements)

    return response


@login_required(login_url='login')
def profile(request):
    return render(request, 'accounts/profile.html', {
        'profile_user': request.user
    })


@login_required(login_url='login')
def upload_profile_picture(request):

    if request.method == 'POST':

        if 'profile_picture' not in request.FILES:
            messages.error(request, 'Please select an image.')
            return redirect('profile')

        image = request.FILES['profile_picture']

        allowed_extensions = ['jpg', 'jpeg', 'png', 'webp']
        extension = image.name.rsplit('.', 1)[-1].lower()

        if extension not in allowed_extensions:
            messages.error(
                request,
                'Only JPG, JPEG, PNG and WEBP images are allowed.'
            )
            return redirect('profile')

        if image.size > 5 * 1024 * 1024:
            messages.error(
                request,
                'Image size must be less than 5 MB.'
            )
            return redirect('profile')

        user = request.user
        user.profile_picture = image
        user.save()

        messages.success(
            request,
            'Profile picture uploaded successfully!'
        )

        return redirect('profile')

    return redirect('profile')


@login_required(login_url='login')
def remove_profile_picture(request):

    if request.method == 'POST':
        user = request.user

        if user.profile_picture:
            user.profile_picture.delete(save=False)
            user.profile_picture = None
            user.save()

            messages.success(
                request,
                'Profile picture removed successfully!'
            )
        else:
            messages.error(
                request,
                'No profile picture found.'
            )

    return redirect('profile')


@login_required(login_url='login')
def edit_profile(request):

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()

        if not username:
            messages.error(request, 'Username cannot be empty.')

        elif User.objects.filter(username=username).exclude(
            pk=request.user.pk
        ).exists():
            messages.error(request, 'Username already exists.')

        else:
            user = request.user
            user.username = username
            user.email = email
            user.first_name = first_name
            user.last_name = last_name
            user.save()

            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')

    return render(request, 'accounts/edit_profile.html', {
        'profile_user': request.user
    })


@login_required(login_url='login')
def change_password(request):

    if request.method == 'POST':
        old_password = request.POST.get('old_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')

        if not request.user.check_password(old_password):
            messages.error(request, 'Current password is incorrect.')

        elif new_password != confirm_password:
            messages.error(request, 'New passwords do not match.')

        else:
            try:
                validate_password(new_password, request.user)

                user = request.user
                user.set_password(new_password)
                user.save()

                update_session_auth_hash(request, user)

                messages.success(
                    request,
                    'Password changed successfully!'
                )
                return redirect('profile')

            except ValidationError as error:
                for message in error.messages:
                    messages.error(request, message)

    return render(request, 'accounts/change_password.html')


@login_required(login_url='login')
@user_passes_test(is_admin, login_url='dashboard')
def user_list(request):

    search_query = request.GET.get('search', '').strip()

    users = User.objects.all().order_by('-date_joined')

    if search_query:
        users = users.filter(
            username__icontains=search_query
        ) | users.filter(
            email__icontains=search_query
        ) | users.filter(
            first_name__icontains=search_query
        ) | users.filter(
            last_name__icontains=search_query
        )

    context = {
        'users': users,
        'search_query': search_query,
        'total_users': User.objects.count(),
    }

    return render(request, 'accounts/user_list.html', context)


@login_required(login_url='login')
@user_passes_test(is_admin, login_url='dashboard')
def user_detail(request, user_id):

    selected_user = get_object_or_404(User, pk=user_id)

    return render(request, 'accounts/user_detail.html', {
        'selected_user': selected_user
    })


@login_required(login_url='login')
@user_passes_test(is_admin, login_url='dashboard')
def change_user_role(request, user_id):

    selected_user = get_object_or_404(User, pk=user_id)

    if request.method == 'POST':

        new_role = request.POST.get('role')

        valid_roles = ['ADMIN', 'PROJECT_MANAGER', 'TEAM_MEMBER']

        if selected_user.is_superuser:
            messages.error(request, 'Superuser role cannot be changed.')

        elif selected_user.pk == request.user.pk:
            messages.error(request, 'You cannot change your own role.')

        elif new_role not in valid_roles:
            messages.error(request, 'Invalid role selected.')

        else:
            selected_user.role = new_role
            selected_user.save()

            messages.success(
                request,
                f'{selected_user.username} role updated successfully!'
            )

        return redirect('user_detail', user_id=selected_user.id)

    return redirect('user_detail', user_id=selected_user.id)


@login_required(login_url='login')
@user_passes_test(is_admin, login_url='dashboard')
def toggle_user_status(request, user_id):

    selected_user = get_object_or_404(User, pk=user_id)

    if request.method != 'POST':
        return redirect('user_detail', user_id=selected_user.id)

    if selected_user.is_superuser:
        messages.error(request, 'Superuser account status cannot be changed.')

    elif selected_user.pk == request.user.pk:
        messages.error(request, 'You cannot deactivate your own account.')

    else:
        selected_user.is_active = not selected_user.is_active
        selected_user.save(update_fields=['is_active'])

        if selected_user.is_active:
            messages.success(
                request,
                f'{selected_user.username} account activated successfully!'
            )
        else:
            messages.success(
                request,
                f'{selected_user.username} account deactivated successfully!'
            )

    return redirect('user_detail', user_id=selected_user.id)


@login_required(login_url='login')
@user_passes_test(is_admin, login_url='dashboard')
def delete_user(request, user_id):

    selected_user = get_object_or_404(User, pk=user_id)

    if selected_user.is_superuser:
        messages.error(request, 'Superuser account cannot be deleted.')
        return redirect('user_list')

    if selected_user.pk == request.user.pk:
        messages.error(request, 'You cannot delete your own account.')
        return redirect('user_list')

    if request.method == 'POST':
        username = selected_user.username
        selected_user.delete()

        messages.success(
            request,
            f'User {username} deleted successfully!'
        )

        return redirect('user_list')

    return render(request, 'accounts/delete_user.html', {
        'selected_user': selected_user
    })
