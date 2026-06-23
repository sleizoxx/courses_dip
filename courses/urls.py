from django.urls import path
from . import views

urlpatterns = [
    path('', views.course_list, name='courses'),
    path('contacts/', views.contacts, name='contacts'),

    path('course/<int:course_id>/', views.course_detail, name='course_detail'),
    path('lesson/<int:lesson_id>/', views.lesson_detail, name='lesson_detail'),
    path('lesson/<int:lesson_id>/complete/', views.complete_lesson, name='complete_lesson'),
    path('lesson/<int:lesson_id>/test/', views.take_lesson_test, name='take_lesson_test'),
    path('lesson/<int:lesson_id>/test/manage/', views.manage_lesson_test, name='manage_lesson_test'),
    path('enroll/<int:course_id>/', views.enroll_course, name='enroll_course'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('users/', views.users_list, name='users_list'),
    path('users/<int:user_id>/', views.edit_user, name='edit_user'),
    path('users/<int:user_id>/delete/', views.delete_user, name='delete_user'),
    path('teacher/courses/', views.teacher_courses_list, name='teacher_courses_list'),
    path('create-course/', views.create_course, name='create_course'),
    path('course/<int:course_id>/edit/', views.edit_course, name='edit_course'),
    path('course/<int:course_id>/delete/', views.delete_course, name='delete_course'),
    path('course/<int:course_id>/add-lesson/', views.add_lesson, name='add_lesson'),
    path('lesson/<int:lesson_id>/edit/', views.edit_lesson, name='edit_lesson'),
    path('lesson/<int:lesson_id>/delete/', views.delete_lesson, name='delete_lesson'),
    path('register/', views.register, name='register'),
]
