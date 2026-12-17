"""应用路由。"""
from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("health/", views.health_check, name="health"),
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("captcha/", views.captcha_view, name="captcha"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard_view, name="dashboard_page"),
    path("species/", views.species_list, name="species_list"),
    path("species/save/", views.species_save, name="species_save"),
    path("species/save/<int:pk>/", views.species_save, name="species_edit"),
    path("species/delete/<int:pk>/", views.species_delete, name="species_delete"),
    path("species/batch-delete/", views.species_batch_delete, name="species_batch_delete"),
    path("species/import/", views.species_import, name="species_import"),
    path("species/template/", views.species_template, name="species_template"),
    path("animals/", views.animal_list, name="animal_list"),
    path("animals/save/", views.animal_save, name="animal_save"),
    path("animals/save/<int:pk>/", views.animal_save, name="animal_edit"),
    path("animals/delete/<int:pk>/", views.animal_delete, name="animal_delete"),
    path("animals/batch-delete/", views.animal_batch_delete, name="animal_batch_delete"),
    path("animals/import/", views.animal_import, name="animal_import"),
    path("animals/export/", views.animal_export, name="animal_export"),
    path("animals/template/", views.animal_template, name="animal_template"),
    path("adoptions/", views.adoption_list, name="adoption_list"),
    path("adoptions/save/", views.adoption_save, name="adoption_save"),
    path("adoptions/save/<int:pk>/", views.adoption_save, name="adoption_edit"),
    path("adoptions/delete/<int:pk>/", views.adoption_delete, name="adoption_delete"),
    path("adoptions/batch-delete/", views.adoption_batch_delete, name="adoption_batch_delete"),
    path("statistics/", views.statistics_view, name="statistics"),
    path("api/stats/", views.statistics_data, name="stats_data"),
    path("logs/", views.operation_log_list, name="operation_logs"),
]
