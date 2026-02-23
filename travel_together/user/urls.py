from django.urls import path
from . import views
from . import frontend_views
from . import api_views

urlpatterns = [
    # Legacy routes
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('create-group/', views.create_group, name='create_group'),
    path('join-group/<int:group_id>/', views.join_group, name='join_group'),
    
    # New travel matching platform routes
    path('setup-profile/', views.setup_profile, name='setup_profile'),
    path('discover/', views.discover, name='discover'),
    path('destination/search/', frontend_views.destination_search, name='destination_search'),
    path('destination/suggest/', frontend_views.suggest_destination, name='suggest_destination'),
    path('destination/<int:guide_id>/', frontend_views.destination_detail, name='destination_detail'),
    path('destination/dynamic/', frontend_views.dynamic_destination, name='dynamic_destination'),
    path('destination/autocomplete/', api_views.destination_autocomplete, name='destination_autocomplete'),
    path('destination/no-result/', frontend_views.no_result, name='no_result'),
    path('partner/<int:user_id>/', views.partner_profile, name='partner_profile'),
    path('send-request/<int:user_id>/', views.send_travel_request, name='send_travel_request'),
    path('requests/', views.view_requests, name='view_requests'),
    path('respond-request/<int:request_id>/', views.respond_request, name='respond_request'),
    path('accepted-partners/', views.accepted_partners, name='accepted_partners'),
    path('leave-review/<int:user_id>/', views.leave_review, name='leave_review'),
    # Safety & utility
    path('block/<int:user_id>/', views.block_user, name='block_user'),
    path('report/<int:user_id>/', views.report_user, name='report_user'),
    # Shortlist
    path('shortlist/add/<int:user_id>/', views.add_shortlist, name='add_shortlist'),
    path('shortlist/remove/<int:user_id>/', views.remove_shortlist, name='remove_shortlist'),
    path('shortlist/', views.view_shortlist, name='view_shortlist'),
    # Messaging (post-acceptance)
    path('message/send/<int:user_id>/', views.send_message, name='send_message'),
]
