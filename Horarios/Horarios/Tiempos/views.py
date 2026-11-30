from django.http import JsonResponse, request
from django.shortcuts import render

from .models import BloqueHorario, Curso, Docente, Horario


def Horarios_create(request):
    dias = BloqueHorario.DIAS_SEMANA
    horarios = Horario.objects.select_related(
        "curso",
        "docente",
        "aula",
        "bloque",
    )

    bloques = {}
    for horario in horarios:
        intervalo = (horario.bloque.hora_inicio, horario.bloque.hora_fin)
        por_dia = bloques.setdefault(intervalo, {})
        por_dia.setdefault(horario.bloque.dia_semana, []).append(horario)

    filas = [
        {
            "hora_inicio": inicio,
            "hora_fin": fin,
            "celdas": [
                bloques[(inicio, fin)].get(codigo, [])
                for codigo, _ in dias
            ],
        }
        for inicio, fin in sorted(bloques)
    ]

    return render(
        request,
        "index.html",
        {"dias": dias, "filas": filas, "colspan": len(dias) + 1},
    )
    
def datos_de_viaje_pruba(json_data):
    
    actividades = Docente.objects.all()
    
    return JsonResponse({
        "datos" : list(actividades.values())
    })
    

from django.shortcuts import render

def pagina_viaje(request):
    return render(request, "pagina_viaje.html")

def guardar_datos(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        apellido = request.POST.get('apellido')
        # Aquí puedes guardar los datos en la base de datos o realizar otras acciones necesarias
        return JsonResponse({'mensaje': 'Datos guardados correctamente'})
    else:
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    ultimo_orden = Docente.objects.aggregate(Max('orden'))['orden__max'] or 0
    nuevo_orden = ultimo_orden + 1
    

