import json

from django.db import transaction
from django.db.models import ProtectedError
from django.http import JsonResponse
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


def datos_de_viaje_pruba(request):
    """Devuelve los docentes guardados en db.sqlite3."""
    docentes = Docente.objects.order_by("id")

    return JsonResponse({
        "datos": list(docentes.values()),
    })


def pagina_viaje(request):
    return render(request, "pagina_viaje.html")


def guardar_datos(request):
    """Crea o actualiza docentes en la base de datos.

    Recibe por POST el campo ``docentes`` con una lista JSON de filas:
    ``[{"id": 1, "codigo_docente": "01", "nombres": "...", ...}]``.
    Si ``id`` viene vacío se crea un docente nuevo, si viene un id
    existente se actualiza. Todo se guarda en una sola transacción.
    """
    if request.method != "POST":
        return JsonResponse({"error": "Método no permitido"}, status=405)

    try:
        docentes = json.loads(request.POST.get("docentes", "[]"))
    except (TypeError, ValueError):
        return JsonResponse({"error": "Los datos enviados no son válidos."}, status=400)

    if not isinstance(docentes, list):
        return JsonResponse({"error": "El formato de los datos es inválido."}, status=400)

    if not docentes:
        return JsonResponse({"error": "No hay datos para guardar."}, status=400)

    errores = []
    guardados = []

    with transaction.atomic():
        for indice, fila in enumerate(docentes, start=1):
            if not isinstance(fila, dict):
                errores.append(f"Fila {indice}: formato inválido.")
                continue

            docente_id = fila.get("id")
            codigo = str(fila.get("codigo_docente", "")).strip()
            nombres = str(fila.get("nombres", "")).strip()
            apellidos = str(fila.get("apellidos", "")).strip()
            especialidad = str(fila.get("especialidad", "")).strip()

            if not codigo or not nombres or not apellidos:
                errores.append(
                    f"Fila {indice}: el código, los nombres y los apellidos son obligatorios."
                )
                continue

            docente = None
            if docente_id:
                docente = Docente.objects.filter(pk=docente_id).first()
                if docente is None:
                    errores.append(f"Fila {indice}: el docente indicado no existe.")
                    continue

            repetido = Docente.objects.filter(codigo_docente=codigo)
            if docente is not None:
                repetido = repetido.exclude(pk=docente.pk)
            if repetido.exists():
                errores.append(
                    f"Fila {indice}: el código '{codigo}' ya está registrado."
                )
                continue

            if docente is None:
                docente = Docente()

            docente.codigo_docente = codigo
            docente.nombres = nombres
            docente.apellidos = apellidos
            docente.especialidad = especialidad
            docente.save()

            guardados.append({
                "id": docente.pk,
                "codigo_docente": docente.codigo_docente,
                "nombres": docente.nombres,
                "apellidos": docente.apellidos,
                "especialidad": docente.especialidad,
            })

        if errores:
            # Si alguna fila falla no se guarda nada (todo o nada).
            transaction.set_rollback(True)
            return JsonResponse(
                {"error": "No se guardó ningún dato.", "errores": errores},
                status=400,
            )

    return JsonResponse({
        "mensaje": f"Se guardaron {len(guardados)} docente(s) en la base de datos.",
        "docentes": guardados,
    })


def eliminar_docente(request, docente_id):
    """Elimina un docente de db.sqlite3.

    Recibe el id del docente en la URL y se invoca por POST (con el token
    CSRF incluido). Si el docente está siendo usado por un horario, la
    eliminación se rechaza porque la relación usa ``on_delete=PROTECT``.
    """
    if request.method != "POST":
        return JsonResponse({"error": "Método no permitido"}, status=405)

    docente = Docente.objects.filter(pk=docente_id).first()
    if docente is None:
        return JsonResponse({"error": "El docente indicado no existe."}, status=404)

    try:
        with transaction.atomic():
            docente.delete()
    except ProtectedError:
        return JsonResponse(
            {
                "error": (
                    "No se puede eliminar: el docente tiene horarios "
                    "asignados en la base de datos."
                )
            },
            status=409,
        )

    return JsonResponse({
        "mensaje": f"Se eliminó el docente {docente.apellidos}, {docente.nombres}.",
        "id": docente_id,
    })
