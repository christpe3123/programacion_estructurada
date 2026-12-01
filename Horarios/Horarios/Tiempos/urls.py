
from django.urls import path
from.import views




urlpatterns = [
    path('', views.Horarios_create, name='horarios_create'),
    path('prueba/',views.datos_de_viaje_pruba, name='datos_de_viaje_pruba'),
    
    
    path('viaje/', views.pagina_viaje, name='pagina_viaje'),
    path('guardar_datos/', views.guardar_datos, name='guardar_datos'),
    path('eliminar_docente/<int:docente_id>/', views.eliminar_docente, name='eliminar_docente'),
]
