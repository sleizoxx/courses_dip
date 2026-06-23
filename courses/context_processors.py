def is_teacher_context(request):
    user = request.user

    is_teacher = False

    if user.is_authenticated:
        is_teacher = user.is_superuser or (
            hasattr(user, 'profile') and user.profile.role == 'teacher'
        )

    return {
        'is_teacher': is_teacher
    }