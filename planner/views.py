
import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from user_service import UserService
from team_service import TeamService
from project_board_service import ProjectBoardService


SERVICES = {
    "users": UserService,
    "teams": TeamService,
    "boards": ProjectBoardService,
}

ALLOWED_ACTIONS = {
    "users": {
        "create": "create_user",
        "list": "list_users",
        "describe": "describe_user",
        "update": "update_user",
        "teams": "get_user_teams",
    },
    "teams": {
        "create": "create_team",
        "list": "list_teams",
        "describe": "describe_team",
        "update": "update_team",
        "add-users": "add_users_to_team",
        "remove-users": "remove_users_from_team",
        "users": "list_team_users",
    },
    "boards": {
        "create": "create_board",
        "close": "close_board",
        "add-task": "add_task",
        "update-task-status": "update_task_status",
        "list": "list_boards",
        "export": "export_board",
    },
}


@csrf_exempt
def api_dispatch(request, resource, action):
    """Dispatch JSON API requests to the existing service methods."""

    if request.method != "POST":
        response = JsonResponse(
            {"error": "Only POST requests are supported"},
            status=405,
        )
        response["Allow"] = "POST"
        return response

    if resource not in SERVICES:
        return JsonResponse(
            {"error": "Unknown resource"},
            status=404,
        )

    method_name = ALLOWED_ACTIONS[resource].get(action)

    if method_name is None:
        return JsonResponse(
            {"error": "Unknown action"},
            status=404,
        )

    try:
        payload = json.loads(request.body.decode("utf-8"))

        if not isinstance(payload, dict):
            return JsonResponse(
                {"error": "Request body must be a JSON object"},
                status=400,
            )

        service = SERVICES[resource]()
        method = getattr(service, method_name)

        import inspect

        import inspect

        parameters = inspect.signature(method).parameters

        if len(parameters) == 0:
          result = method()
        else:
         result = method(json.dumps(payload))
        if result is None or result == "":
            result = {}

        if isinstance(result, str):
            try:
                result = json.loads(result)
            except json.JSONDecodeError:
                result = {"result": result}

        return JsonResponse(
            result,
            safe=not isinstance(result, list),
        )

    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Request body must contain valid JSON"},
            status=400,
        )

    except ValueError as exc:
        return JsonResponse(
            {"error": str(exc)},
            status=400,
        )

    except Exception:
        # Log the full exception server-side during development.
        import logging
        logging.getLogger(__name__).exception("API request failed")

        return JsonResponse(
            {"error": "Internal server error"},
            status=500,
        )
