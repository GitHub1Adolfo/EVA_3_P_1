from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.db import IntegrityError, models
from django.contrib.auth.hashers import check_password
import re

from .models import Mascota, UsuarioRegistrado, Cliente, Solicitud, Adopcion, Profile
from .forms import RegisterForm, MascotaForm, AdopcionForm


# ==================== VISTAS PÚBLICAS ====================

def index(request):
    """Página principal - muestra mascotas destacadas"""
    mascotas_destacadas = Mascota.objects.all()[:4]
    context = {
        'mascotas_destacadas': mascotas_destacadas
    }
    return render(request, 'mascotas/index.html', context)


def galeria(request):
    """Galería completa de mascotas"""
    mascotas = Mascota.objects.all()
    context = {
        'mascotas': mascotas
    }
    return render(request, 'mascotas/galeria.html', context)


def quienes_somos(request):
    """Página informativa de la ONG"""
    return render(request, 'mascotas/quienes_somos.html')


# ==================== SISTEMA DE REGISTRO PÚBLICO ====================

def formulario(request):
    """Registro de nuevos usuarios públicos"""
    if request.method == 'POST':
        nombres = request.POST.get('nombres', '').strip()
        apellidos = request.POST.get('apellidos', '').strip()
        correo = request.POST.get('correo', '').strip()
        usuario = request.POST.get('usuario', '').strip()
        contraseña = request.POST.get('contraseña', '').strip()
        telefono = request.POST.get('telefono', '').strip()
        
        errores = validar_datos_registro(nombres, apellidos, correo, usuario, contraseña, telefono)
        
        if errores:
            for error in errores:
                messages.error(request, error)
            return render(request, 'mascotas/formulario.html', {
                'nombres': nombres,
                'apellidos': apellidos,
                'correo': correo,
                'usuario': usuario,
                'telefono': telefono
            })
        
        try:
            nuevo_usuario = UsuarioRegistrado(
                nombres=nombres,
                apellidos=apellidos,
                correo=correo,
                usuario=usuario,
                contraseña=contraseña,
                telefono=telefono
            )
            nuevo_usuario.save()
            
            messages.success(
                request, 
                f'¡Registro exitoso! Bienvenido/a {nombres}, tu cuenta ha sido creada.'
            )
            return redirect('mascotas:login')
            
        except IntegrityError as e:
            manejar_error_integridad(request, e)
            return render(request, 'mascotas/formulario.html', {
                'nombres': nombres,
                'apellidos': apellidos,
                'correo': correo,
                'usuario': usuario,
                'telefono': telefono
            })
        
        except Exception:
            messages.error(request, 'Ocurrió un error inesperado. Inténtelo de nuevo.')
            return render(request, 'mascotas/formulario.html')
    
    return render(request, 'mascotas/formulario.html')


def user_login(request):
    """Login para usuarios públicos"""
    if request.method == 'POST':
        usuario_input = request.POST.get('usuario', '').strip()
        contraseña_input = request.POST.get('contraseña', '').strip()
        
        if not usuario_input or not contraseña_input:
            messages.error(request, 'Complete todos los campos.')
            return render(request, 'mascotas/login.html', {'usuario': usuario_input})
        
        try:
            usuario_obj = UsuarioRegistrado.objects.filter(
                models.Q(usuario=usuario_input) | models.Q(correo=usuario_input)
            ).first()
            
            if usuario_obj and usuario_obj.activo:
                if check_password(contraseña_input, usuario_obj.contraseña):
                    request.session['usuario_id'] = usuario_obj.id
                    request.session['usuario_nombre'] = usuario_obj.nombres
                    
                    messages.success(request, f'¡Bienvenido/a {usuario_obj.nombres}!')
                    return redirect('mascotas:index')
                else:
                    messages.error(request, 'Contraseña incorrecta.')
            else:
                if usuario_obj and not usuario_obj.activo:
                    messages.error(request, 'Tu cuenta está desactivada.')
                else:
                    messages.error(request, 'Usuario no encontrado.')
            
        except Exception:
            messages.error(request, 'Error al procesar el login.')
        
        return render(request, 'mascotas/login.html', {'usuario': usuario_input})
    
    return render(request, 'mascotas/login.html')


# ==================== SISTEMA ADMINISTRATIVO ====================

def register(request):
    """Registro de usuarios administradores"""
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.save()
            Profile.objects.create(
                user=user,
                run=form.cleaned_data['run'],
                apellido=form.cleaned_data['apellido'],
                fono=form.cleaned_data['fono'],
                estado=form.cleaned_data['estado']
            )
            messages.success(request, "✅ Usuario administrador registrado.")
            return redirect("listas") 
        else:
            messages.error(request, "❌ Error al registrar. Verifica los datos.")
    else:
        form = RegisterForm()
    return render(request, "mascotas/register.html", {"form": form})


def admin_login(request):
    """Login para administradores Django"""
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("home")
        else:
            messages.error(request, "Usuario o contraseña incorrectos.")
    return render(request, "mascotas/admin_login.html")


@login_required
def user_logout(request):
    """Cerrar sesión de administradores"""
    logout(request)
    return redirect('home')


# ==================== GESTIÓN DE MASCOTAS ====================

@login_required
def register_pet(request):
    """Registrar nueva mascota"""
    if request.method == "POST":
        form = MascotaForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "✅ Mascota registrada correctamente.")
            return redirect('listas') 
    else:
        form = MascotaForm()
    return render(request, 'mascotas/register_pet.html', {'form': form})


@login_required
def eliminar_mascota(request, mascota_id):
    """Eliminar mascota"""
    mascota = get_object_or_404(Mascota, id=mascota_id)
    mascota.delete()
    messages.success(request, f"Mascota {mascota.nombre} eliminada.")
    return redirect('listas')


@login_required
def actualizar_mascota(request, mascota_id):
    """Actualizar datos de mascota"""
    mascota = get_object_or_404(Mascota, id=mascota_id)
    if request.method == "POST":
        form = MascotaForm(request.POST, request.FILES, instance=mascota)
        if form.is_valid():
            form.save()
            messages.success(request, f"Mascota {mascota.nombre} actualizada.")
            return redirect('listas')
    else:
        form = MascotaForm(instance=mascota)
    return render(request, "mascotas/register_pet.html", {"form": form})


# ==================== GESTIÓN DE USUARIOS ====================

@login_required
def listas(request):
    """Panel administrativo con todas las listas"""
    users = User.objects.all()
    profiles = Profile.objects.all()
    user_profiles = []
    profiles_dict = {p.user.id: p for p in profiles}
    
    for user in users:
        profile = profiles_dict.get(user.id)
        user_profiles.append((user, profile))
    
    mascotas = Mascota.objects.all()
    adopciones = Adopcion.objects.all().order_by('-fecha_adopcion')
    
    return render(request, 'mascotas/listas.html', {
        'user_profiles': user_profiles,
        'mascotas': mascotas,
        'adopciones': adopciones
    })


@login_required
def eliminar_usuario(request, user_id):
    """Eliminar usuario administrador"""
    if request.user.id == user_id:
        messages.error(request, "No puedes eliminar tu propia cuenta.")
        return redirect('listas')
    user = get_object_or_404(User, id=user_id)
    user.delete()
    messages.success(request, f"Usuario {user.username} eliminado.")
    return redirect('listas')


@login_required
def actualizar_usuario(request, user_id):
    """Actualizar usuario administrador"""
    user = get_object_or_404(User, id=user_id)
    profile, created = Profile.objects.get_or_create(user=user)
    
    if not request.user.is_staff and request.user != user:
        messages.error(request, "No tienes permiso.")
        return redirect('listas')
    
    if request.method == "POST":
        form = RegisterForm(request.POST, instance=user)
        if form.is_valid():
            user.username = form.cleaned_data['username']
            user.email = form.cleaned_data['email']
            user.save()
            
            profile.run = form.cleaned_data.get('run')
            profile.apellido = form.cleaned_data.get('apellido')
            profile.fono = form.cleaned_data.get('fono')
            profile.estado = form.cleaned_data.get('estado')
            profile.save()
            
            messages.success(request, f"Usuario {user.username} actualizado.")
            return redirect('listas')
    else:
        initial_data = {
            'username': user.username,
            'email': user.email,
            'run': profile.run,
            'apellido': profile.apellido,
            'fono': profile.fono,
            'estado': profile.estado,
        }
        form = RegisterForm(initial=initial_data, instance=user)
    return render(request, "mascotas/update_user.html", {"form": form})


# ==================== GESTIÓN DE ADOPCIONES ====================

@login_required
def crear_adopcion(request):
    """Registrar nueva adopción"""
    if request.method == 'POST':
        form = AdopcionForm(request.POST)
        if form.is_valid():
            adopcion = form.save(commit=False)
            adopcion.save()
            messages.success(request, "✅ Adopción registrada.")
            return redirect('listas')
        else:
            messages.error(request, "❌ Verifica los datos.")
    else:
        form = AdopcionForm()
    return render(request, 'mascotas/adopcion.html', {'form': form})


@login_required
def eliminar_adopcion(request, adopcion_id):
    """Eliminar registro de adopción"""
    adopcion = get_object_or_404(Adopcion, id=adopcion_id)
    adopcion.delete()
    messages.success(request, f"Adopción de {adopcion.nombre_mascota} eliminada.")
    return redirect('listas')


@login_required
def actualizar_adopcion(request, adopcion_id):
    """Actualizar datos de adopción"""
    adopcion = get_object_or_404(Adopcion, id=adopcion_id)
    if request.method == 'POST':
        run_cliente = request.POST.get('run_cliente')
        nombre_mascota = request.POST.get('nombre_mascota')
        id_mascota = request.POST.get('id_mascota')
        detalle = request.POST.get('detalle')
        
        if not run_cliente or not nombre_mascota or not id_mascota:
            messages.error(request, "⚠️ Todos los campos son obligatorios.")
            return redirect('actualizar_adopcion', adopcion_id=adopcion.id)
        
        adopcion.run_cliente = run_cliente
        adopcion.nombre_mascota = nombre_mascota
        adopcion.id_mascota = id_mascota
        adopcion.detalle = detalle
        adopcion.save()
        
        messages.success(request, f"✅ Adopción actualizada.")
        return redirect('listas')
    
    context = {'adopcion': adopcion}
    return render(request, 'mascotas/actualizar_adopcion.html', context)


# ==================== FUNCIONES AUXILIARES ====================

def validar_datos_registro(nombres, apellidos, correo, usuario, contraseña, telefono):
    """Valida datos del formulario"""
    errores = []
    
    if not nombres:
        errores.append("El campo Nombres es obligatorio.")
    if not apellidos:
        errores.append("El campo Apellidos es obligatorio.")
    if not correo:
        errores.append("El campo Correo es obligatorio.")
    if not usuario:
        errores.append("El campo Usuario es obligatorio.")
    if not contraseña:
        errores.append("El campo Contraseña es obligatorio.")
    if not telefono:
        errores.append("El campo Teléfono es obligatorio.")
    
    if correo and not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', correo):
        errores.append("El formato del correo no es válido.")
    
    if contraseña and len(contraseña) < 6:
        errores.append("La contraseña debe tener al menos 6 caracteres.")
    
    if usuario and len(usuario) < 3:
        errores.append("El usuario debe tener al menos 3 caracteres.")
    
    return errores


def manejar_error_integridad(request, error):
    """Maneja errores de duplicación"""
    error_str = str(error)
    if 'correo' in error_str:
        messages.error(request, 'Este correo ya está registrado.')
    elif 'usuario' in error_str:
        messages.error(request, 'Este usuario ya está en uso.')
    else:
        messages.error(request, 'Error al registrar. Inténtelo de nuevo.')

# Create your views here.
