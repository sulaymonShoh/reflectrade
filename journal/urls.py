from django.urls import path
from . import views

app_name = 'journal'

urlpatterns = [
    path('', views.index, name='index'),
    path('trades/partial/', views.trade_list_partial, name='trade_list_partial'),
    path('stats/partial/', views.stats_partial, name='stats_partial'),
    path('api/chart-data/', views.chart_data_api, name='chart_data_api'),
    path('trades/create/', views.trade_create, name='trade_create'),
    path('trades/<int:pk>/edit/', views.trade_edit, name='trade_edit'),
    path('trades/<int:pk>/delete/', views.trade_delete, name='trade_delete'),
    path('trades/<int:pk>/detail/', views.trade_detail, name='trade_detail'),
    path('settings/', views.account_settings_view, name='account_settings'),
    path('seed-demo/', views.seed_demo_trades, name='seed_demo'),
]
