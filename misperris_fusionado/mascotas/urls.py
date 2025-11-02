from django.urls import path
from . import views

app_name = 'mascotas'

urlpatterns = [
    # Páginas públicas
    path('', views.index, name='index'),
    path('galeria/', views.galeria, name='galeria'),
    path('quienes-somos/', views.quienes_somos, name='quienes_somos'),
    
    # Registro y login público
    path('formulario/', views.formulario, name='formulario'),
    path('login/', views.user_login, name='login'),
    
    # Administración - login y registro
    path('admin-login/', views.admin_login, name='admin_login'),
    path('register/', views.register, name='register'),
    path('logout/', views.user_logout, name='user_logout'),
    
    # Gestión de mascotas
    path('register-pet/', views.register_pet, name='register_pet'),
    path('eliminar-mascota/<int:mascota_id>/', views.eliminar_mascota, name='eliminar_mascota'),
    path('actualizar-mascota/<int:mascota_id>/', views.actualizar_mascota, name='actualizar_mascota'),
    
    # Gestión de usuarios
    path('listas/', views.listas, name='listas'),
    path('eliminar-usuario/<int:user_id>/', views.eliminar_usuario, name='eliminar_usuario'),
    path('actualizar-usuario/<int:user_id>/', views.actualizar_usuario, name='actualizar_usuario'),
    
    # Gestión de adopciones
    path('adopcion/', views.crear_adopcion, name='adopcion'),
    path('eliminar-adopcion/<int:adopcion_id>/', views.eliminar_adopcion, name='eliminar_adopcion'),
    path('actualizar-adopcion/<int:adopcion_id>/', views.actualizar_adopcion, name='actualizar_adopcion'),
]
