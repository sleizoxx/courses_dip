from django.contrib import admin
from .models import (
    Profile,
    Course,
    Lesson,
    Enrollment,
    Progress,
    LessonTest,
    TestQuestion,
    TestAnswerOption,
    TestAttempt,
)


admin.site.register(Profile)
admin.site.register(Course)
admin.site.register(Lesson)
admin.site.register(Enrollment)
admin.site.register(Progress)
admin.site.register(LessonTest)
admin.site.register(TestQuestion)
admin.site.register(TestAnswerOption)
admin.site.register(TestAttempt)
