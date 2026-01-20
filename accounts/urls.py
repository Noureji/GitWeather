from django.urls import path
from .views import login_view, register_view,index,logout_view



urlpatterns = [
    path("",index, name="index"),
    path("login/", login_view, name="login"),
    path("register/", register_view, name="register"),
     path("logout/", logout_view, name="logout"),

]