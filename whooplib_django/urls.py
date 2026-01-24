from django.urls import path
from .views import WhoopAuthView, WhoopCallbackView, WhoopDisconnectView

app_name = 'whooplib_django'

urlpatterns = [
    path('connect/', WhoopAuthView.as_view(), name='connect'),
    path('callback/', WhoopCallbackView.as_view(), name='callback'),
    path('disconnect/', WhoopDisconnectView.as_view(), name='disconnect'),
]