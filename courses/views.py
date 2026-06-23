from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth import login
from .models import (
    Course,
    Enrollment,
    Profile,
    Lesson,
    Progress,
    LessonTest,
    TestQuestion,
    TestAnswerOption,
    TestAttempt,
)

def register(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        age = request.POST.get('age', '').strip()
        password = request.POST.get('password', '')

        if not username or not password or not first_name or not last_name or not age:
            return render(request, 'registration/register.html', {
                'error': 'Заполните все поля.',
                'username': username,
                'first_name': first_name,
                'last_name': last_name,
                'age': age,
            })

        try:
            age_value = int(age)
            if age_value <= 0:
                raise ValueError
        except ValueError:
            return render(request, 'registration/register.html', {
                'error': 'Возраст должен быть положительным числом.',
                'username': username,
                'first_name': first_name,
                'last_name': last_name,
                'age': age,
            })

        if User.objects.filter(username=username).exists():
            return render(request, 'registration/register.html', {
                'error': 'Пользователь с таким логином уже существует.',
                'username': username,
                'first_name': first_name,
                'last_name': last_name,
                'age': age,
            })

        user = User.objects.create_user(
            username=username,
            first_name=first_name,
            last_name=last_name,
            password=password
        )

        user.profile.age = age_value
        user.profile.save()

        login(request, user)

        return redirect('courses')

    return render(request, 'registration/register.html')

def is_teacher(user):
    return user.is_superuser or (
        hasattr(user, 'profile') and user.profile.role == 'teacher'
    )


def can_access_course(user, course):
    return course.teacher == user or Enrollment.objects.filter(user=user, course=course).exists()


def get_empty_question_draft():
    return {
        'text': '',
        'options': ['', '', '', ''],
        'correct_option': '1',
    }


def get_test_draft_from_test(test):
    if not test:
        return {
            'enabled': False,
            'title': 'Тест по уроку',
            'pass_percent': 70,
            'questions': [get_empty_question_draft()],
        }

    questions = []
    for question in test.questions.order_by('order').prefetch_related('options'):
        options = list(question.options.order_by('id').values_list('text', flat=True))
        while len(options) < 4:
            options.append('')

        correct_option = '1'
        for index, option in enumerate(question.options.order_by('id'), start=1):
            if option.is_correct:
                correct_option = str(index)
                break

        questions.append({
            'text': question.text,
            'options': options[:4],
            'correct_option': correct_option,
        })

    return {
        'enabled': True,
        'title': test.title,
        'pass_percent': test.pass_percent,
        'questions': questions or [get_empty_question_draft()],
    }


def get_test_draft_from_post(request):
    enabled = request.POST.get('add_test') == 'on'
    title = request.POST.get('test_title', '').strip() or 'Тест по уроку'
    pass_percent = request.POST.get('test_pass_percent', '').strip() or '70'

    question_texts = request.POST.getlist('question_text[]')
    correct_options = request.POST.getlist('correct_option[]')
    option_1_list = request.POST.getlist('option_1[]')
    option_2_list = request.POST.getlist('option_2[]')
    option_3_list = request.POST.getlist('option_3[]')
    option_4_list = request.POST.getlist('option_4[]')

    total_questions = max(
        len(question_texts),
        len(correct_options),
        len(option_1_list),
        len(option_2_list),
        len(option_3_list),
        len(option_4_list),
        1,
    )

    questions = []
    for index in range(total_questions):
        questions.append({
            'text': question_texts[index].strip() if index < len(question_texts) else '',
            'options': [
                option_1_list[index].strip() if index < len(option_1_list) else '',
                option_2_list[index].strip() if index < len(option_2_list) else '',
                option_3_list[index].strip() if index < len(option_3_list) else '',
                option_4_list[index].strip() if index < len(option_4_list) else '',
            ],
            'correct_option': correct_options[index] if index < len(correct_options) else '1',
        })

    return {
        'enabled': enabled,
        'title': title,
        'pass_percent': pass_percent,
        'questions': questions,
    }


def validate_test_draft(test_draft):
    if not test_draft['enabled']:
        return None

    meaningful_questions = []
    incomplete_question_exists = False

    for question in test_draft['questions']:
        has_any_content = question['text'] or any(question['options'])
        is_complete = question['text'] and all(question['options'])

        if is_complete:
            meaningful_questions.append(question)
        elif has_any_content:
            incomplete_question_exists = True

    if not meaningful_questions:
        return 'Добавьте хотя бы один полностью заполненный вопрос для теста.'

    if incomplete_question_exists:
        return 'Если тест включён, каждый добавленный вопрос должен содержать текст и четыре варианта ответа.'

    return None


def save_test_from_draft(lesson, test_draft):
    if not test_draft['enabled']:
        if hasattr(lesson, 'test'):
            lesson.test.delete()
        return

    test, created = LessonTest.objects.get_or_create(
        lesson=lesson,
        defaults={'title': f'Тест по уроку «{lesson.title}»'}
    )

    test.title = test_draft['title'] or f'Тест по уроку «{lesson.title}»'
    try:
        percent_value = int(test_draft['pass_percent'])
    except (TypeError, ValueError):
        percent_value = 70
    test.pass_percent = min(max(percent_value, 1), 100)
    test.save()

    test.questions.all().delete()

    order = 1
    for question_draft in test_draft['questions']:
        if not question_draft['text'] or not all(question_draft['options']):
            continue

        question = TestQuestion.objects.create(
            test=test,
            text=question_draft['text'],
            order=order,
        )

        correct_option = question_draft['correct_option']
        for index, option_text in enumerate(question_draft['options'], start=1):
            TestAnswerOption.objects.create(
                question=question,
                text=option_text,
                is_correct=str(index) == correct_option
            )
        order += 1


def course_list(request):
    courses = Course.objects.all()

    user_courses = []
    teacher_courses = []
    is_teacher_flag = False

    if request.user.is_authenticated:
        user_courses = list(
            Enrollment.objects.filter(user=request.user)
            .values_list('course_id', flat=True)
        )

        is_teacher_flag = is_teacher(request.user)
        if is_teacher_flag:
            teacher_courses = list(
                Course.objects.filter(teacher=request.user)
                .values_list('id', flat=True)
            )

        completed_progress = Progress.objects.filter(
            user=request.user,
            completed=True
        )
        completed_lessons_by_course = {}
        for progress in completed_progress.select_related('lesson__course'):
            course_key = progress.lesson.course_id
            completed_lessons_by_course[course_key] = completed_lessons_by_course.get(course_key, 0) + 1
    else:
        completed_lessons_by_course = {}

    for course in courses:
        total_lessons = course.lessons.count()
        completed_lessons = completed_lessons_by_course.get(course.id, 0)
        course.total_lessons = total_lessons
        course.completed_lessons = completed_lessons

    return render(request, 'courses/courses.html', {
        'courses': courses,
        'user_courses': user_courses,
        'teacher_courses_ids': teacher_courses,
        'is_teacher': is_teacher_flag
    })


def contacts(request):
    is_teacher_flag = request.user.is_authenticated and is_teacher(request.user)

    return render(request, 'courses/contacts.html', {
        'is_teacher': is_teacher_flag,
    })


@login_required
def enroll_course(request, course_id):
    if request.method == "POST":
        course = get_object_or_404(Course, id=course_id)

        Enrollment.objects.get_or_create(
            user=request.user,
            course=course
        )

    return redirect('courses')


@login_required
def my_courses(request):
    enrollments = Enrollment.objects.filter(user=request.user)

    return render(request, 'courses/my_courses.html', {
        'enrollments': enrollments
    })


@login_required
def course_detail(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    is_teacher_flag = is_teacher(request.user)
    is_course_teacher = course.teacher == request.user

    if not can_access_course(request.user, course):
        return redirect('courses')

    lessons = course.lessons.all().order_by('order')

    total_lessons = lessons.count()
    completed_lessons_qs = Progress.objects.filter(
        user=request.user,
        lesson__course=course,
        completed=True
    )
    completed_lessons = completed_lessons_qs.count()
    completed_lessons_ids = set(
        completed_lessons_qs.values_list('lesson_id', flat=True)
    )

    for lesson in lessons:
        lesson.is_completed = lesson.id in completed_lessons_ids
        lesson.has_test = hasattr(lesson, 'test')

    return render(request, 'courses/course_detail.html', {
        'course': course,
        'lessons': lessons,
        'total_lessons': total_lessons,
        'completed_lessons': completed_lessons,
        'is_teacher': is_teacher_flag,
        'is_course_teacher': is_course_teacher,
    })


@login_required
def lesson_detail(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    is_course_teacher = lesson.course.teacher == request.user

    if not can_access_course(request.user, lesson.course):
        return redirect('courses')

    progress, created = Progress.objects.get_or_create(
        user=request.user,
        lesson=lesson
    )

    test = getattr(lesson, 'test', None)
    latest_attempt = None
    if test:
        latest_attempt = TestAttempt.objects.filter(
            user=request.user,
            test=test
        ).order_by('-created_at').first()

    return render(request, 'courses/lesson_detail.html', {
        'lesson': lesson,
        'is_completed': progress.completed,
        'test': test,
        'latest_attempt': latest_attempt,
        'is_course_teacher': is_course_teacher,
    })


@login_required
def complete_lesson(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    is_course_teacher = lesson.course.teacher == request.user

    if not can_access_course(request.user, lesson.course):
        return redirect('courses')

    if hasattr(lesson, 'test') and not is_course_teacher:
        return redirect('take_lesson_test', lesson_id=lesson.id)

    progress, created = Progress.objects.get_or_create(
        user=request.user,
        lesson=lesson
    )

    progress.completed = True
    progress.save()

    return redirect('lesson_detail', lesson_id=lesson.id)


@login_required
def manage_lesson_test(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)

    if not is_teacher(request.user) or lesson.course.teacher != request.user:
        return redirect('courses')

    test, created = LessonTest.objects.get_or_create(
        lesson=lesson,
        defaults={'title': f'Тест по уроку «{lesson.title}»'}
    )

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'save_test':
            title = request.POST.get('title', '').strip()
            pass_percent = request.POST.get('pass_percent', '').strip()

            test.title = title or f'Тест по уроку «{lesson.title}»'
            try:
                percent_value = int(pass_percent)
            except ValueError:
                percent_value = test.pass_percent
            test.pass_percent = min(max(percent_value, 1), 100)
            test.save()

            return redirect('manage_lesson_test', lesson_id=lesson.id)

        if action == 'add_question':
            question_text = request.POST.get('question_text', '').strip()
            correct_option = request.POST.get('correct_option', '1')
            options = [
                request.POST.get('option_1', '').strip(),
                request.POST.get('option_2', '').strip(),
                request.POST.get('option_3', '').strip(),
                request.POST.get('option_4', '').strip(),
            ]

            if question_text and all(options):
                question = TestQuestion.objects.create(
                    test=test,
                    text=question_text,
                    order=test.questions.count() + 1,
                )
                for index, option_text in enumerate(options, start=1):
                    TestAnswerOption.objects.create(
                        question=question,
                        text=option_text,
                        is_correct=str(index) == correct_option
                    )

            return redirect('manage_lesson_test', lesson_id=lesson.id)

        if action == 'delete_question':
            question_id = request.POST.get('question_id')
            question = get_object_or_404(TestQuestion, id=question_id, test=test)
            question.delete()

            for index, item in enumerate(test.questions.order_by('order', 'id'), start=1):
                if item.order != index:
                    item.order = index
                    item.save(update_fields=['order'])

            return redirect('manage_lesson_test', lesson_id=lesson.id)

    questions = test.questions.order_by('order').prefetch_related('options')

    return render(request, 'courses/manage_lesson_test.html', {
        'lesson': lesson,
        'test': test,
        'questions': questions,
    })


@login_required
def take_lesson_test(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    test = get_object_or_404(LessonTest, lesson=lesson)

    if not can_access_course(request.user, lesson.course):
        return redirect('courses')

    questions = list(test.questions.order_by('order').prefetch_related('options'))
    if not questions:
        return redirect('lesson_detail', lesson_id=lesson.id)

    if request.method == 'POST':
        score = 0
        for question in questions:
            answer_id = request.POST.get(f'question_{question.id}')
            correct_option = question.options.filter(is_correct=True).first()
            if correct_option and str(correct_option.id) == answer_id:
                score += 1

        total_questions = len(questions)
        percent = (score / total_questions) * 100 if total_questions else 0
        passed = percent >= test.pass_percent

        TestAttempt.objects.create(
            user=request.user,
            test=test,
            score=score,
            total_questions=total_questions,
            passed=passed,
        )

        progress, created = Progress.objects.get_or_create(
            user=request.user,
            lesson=lesson
        )
        progress.completed = passed
        progress.save()

        return render(request, 'courses/take_lesson_test.html', {
            'lesson': lesson,
            'test': test,
            'questions': questions,
            'submitted': True,
            'score': score,
            'total_questions': total_questions,
            'passed': passed,
        })

    latest_attempt = TestAttempt.objects.filter(
        user=request.user,
        test=test
    ).order_by('-created_at').first()

    return render(request, 'courses/take_lesson_test.html', {
        'lesson': lesson,
        'test': test,
        'questions': questions,
        'latest_attempt': latest_attempt,
    })


@login_required
def profile_view(request):
    profile = request.user.profile
    enrollments = Enrollment.objects.filter(user=request.user)
    is_teacher_flag = is_teacher(request.user)

    teacher_courses = []
    if is_teacher_flag:
        teacher_courses = Course.objects.filter(teacher=request.user)

    return render(request, 'courses/profile.html', {
        'profile': profile,
        'enrollments': enrollments,
        'teacher_courses': teacher_courses,
        'is_teacher': is_teacher_flag,
    })

@login_required
def edit_profile(request):
    profile = request.user.profile

    if request.method == 'POST':
        request.user.first_name = request.POST.get('first_name', '').strip()
        request.user.last_name = request.POST.get('last_name', '').strip()
        profile.english_level = request.POST.get('english_level', profile.english_level)

        age = request.POST.get('age', '').strip()
        if age:
            try:
                age_value = int(age)
                if age_value <= 0:
                    raise ValueError
                profile.age = age_value
            except ValueError:
                return render(request, 'courses/edit_profile.html', {
                    'profile': profile,
                    'english_levels': Profile.ENGLISH_LEVELS,
                    'error': 'Возраст должен быть положительным числом.',
                })
        else:
            profile.age = None

        if request.FILES.get('photo'):
            profile.photo = request.FILES.get('photo')

        request.user.save()
        profile.save()
        return redirect('profile')

    return render(request, 'courses/edit_profile.html', {
        'profile': profile,
        'english_levels': Profile.ENGLISH_LEVELS,
    })

@login_required
def users_list(request):
    if not is_teacher(request.user):
        return redirect('courses')

    users = User.objects.all()

    return render(request, 'courses/users_list.html', {
        'users': users
    })

@login_required
def teacher_courses_list(request):
    if not is_teacher(request.user):
        return redirect('courses')

    courses = Course.objects.filter(teacher=request.user).order_by('-id')

    return render(request, 'courses/teacher_courses_list.html', {
        'courses': courses,
    })

@login_required
def edit_user(request, user_id):
    if not is_teacher(request.user):
        return redirect('courses')

    user = get_object_or_404(User, id=user_id)
    profile = user.profile

    if request.method == 'POST':
        profile.english_level = request.POST.get('english_level')
        profile.role = request.POST.get('role')

        profile.save()
        return redirect('users_list')

    return render(request, 'courses/edit_user.html', {
        'user_obj': user,
        'profile': profile
    })

@login_required
def delete_user(request, user_id):
    if not is_teacher(request.user):
        return redirect('courses')

    user = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        if user == request.user:
            return redirect('users_list')

        user.delete()
        return redirect('users_list')

    return redirect('users_list')

@login_required
def create_course(request):
    if not is_teacher(request.user):
        return redirect('courses')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        image = request.FILES.get('image')

        if not title:
            return render(request, 'courses/create_course.html', {
                'error': 'Введите название курса.',
                'title': title,
                'description': description,
            })

        Course.objects.create(
            title=title,
            description=description,
            image=image,
            teacher=request.user
        )

        return redirect('teacher_courses_list')

    return render(request, 'courses/create_course.html')

@login_required
def edit_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    if not is_teacher(request.user) or course.teacher != request.user:
        return redirect('courses')

    if request.method == 'POST':
        course.title = request.POST.get('title')
        course.description = request.POST.get('description')

        if request.FILES.get('image'):
            course.image = request.FILES.get('image')

        course.save()
        return redirect('course_detail', course_id=course.id)

    return render(request, 'courses/edit_course.html', {
        'course': course
    })

@login_required
def delete_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    if not is_teacher(request.user) or course.teacher != request.user:
        return redirect('courses')

    if request.method == 'POST':
        course.delete()
        return redirect('teacher_courses_list')

    return redirect('teacher_courses_list')

@login_required
def add_lesson(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    if not is_teacher(request.user) or course.teacher != request.user:
        return redirect('courses')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        content = request.POST.get('content', '').strip()
        test_draft = get_test_draft_from_post(request)

        test_error = validate_test_draft(test_draft)
        if test_error:
            return render(request, 'courses/add_lesson.html', {
                'course': course,
                'error': test_error,
                'title': title,
                'content': content,
                'test_draft': test_draft,
            })

        last_lesson = course.lessons.order_by('-order').first()
        order = last_lesson.order + 1 if last_lesson else 1

        lesson = Lesson.objects.create(
            course=course,
            title=title,
            content=content,
            order=order
        )

        save_test_from_draft(lesson, test_draft)

        return redirect('course_detail', course_id=course.id)

    return render(request, 'courses/add_lesson.html', {
        'course': course,
        'test_draft': get_test_draft_from_test(None),
    })

@login_required
def edit_lesson(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)

    if not is_teacher(request.user) or lesson.course.teacher != request.user:
        return redirect('courses')

    if request.method == 'POST':
        lesson.title = request.POST.get('title', '').strip()
        lesson.content = request.POST.get('content', '').strip()
        test_draft = get_test_draft_from_post(request)

        test_error = validate_test_draft(test_draft)
        if test_error:
            return render(request, 'courses/edit_lesson.html', {
                'lesson': lesson,
                'has_test': hasattr(lesson, 'test'),
                'error': test_error,
                'test_draft': test_draft,
            })

        lesson.save()
        save_test_from_draft(lesson, test_draft)

        return redirect('course_detail', course_id=lesson.course.id)

    return render(request, 'courses/edit_lesson.html', {
        'lesson': lesson,
        'has_test': hasattr(lesson, 'test'),
        'test_draft': get_test_draft_from_test(getattr(lesson, 'test', None)),
    })


@login_required
def delete_lesson(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    course_id = lesson.course.id

    if not is_teacher(request.user) or lesson.course.teacher != request.user:
        return redirect('courses')

    if request.method == 'POST':
        lesson.delete()
        return redirect('course_detail', course_id=course_id)

    return redirect('course_detail', course_id=course_id)
