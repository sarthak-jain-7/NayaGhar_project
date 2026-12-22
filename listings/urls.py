from django.urls import path
from . import views
urlpatterns = [
    path('',views.home, name='home'),

    path('register/', views.register, name='register'),

    path('login/', views.user_login, name='login'),

    path('verify-email/', views.verify_email, name='verify_email'),

    path('resend-otp/', views.resend_email_otp, name='resend_email_otp'),

    path('recover-registration/', views.recover_pending_registration, name='recover_pending_registration'),

    path('set-recovery-password/',views.set_recovery_password,name='set_recovery_password'),

    path('tenant-dashboard/',views.tenant_dashboard,name='tenant_dashboard'),

    path('owner-dashboard/',views.owner_dashboard,name='owner_dashboard'),

    path('properties/', views.properties, name='properties'),

    path('add-property/', views.add_property, name='add_property'),

    path('property/<int:property_id>/', views.property_detail, name='property_detail'),

    path('edit-property/<int:property_id>/',views.edit_property,name='edit_property'),

    path('delete-property/<int:property_id>/',views.delete_property,name='delete_property'),

    path('property/<int:property_id>/enquiry/', views.submit_enquiry, name='submit_enquiry'),

    path('logout/', views.user_logout, name='logout'),




]
