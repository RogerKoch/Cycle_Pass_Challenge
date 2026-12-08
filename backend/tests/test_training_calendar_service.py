import backend.api.calendar_routes as routes
import backend.services.training_calendar as service


def test_calendar_service_logic_lives_in_the_service_module_not_in_the_routes():
    for name in ("ensure_week", "training_params", "next_tests", "planned_sessions", "push_planned_workouts"):
        assert getattr(service, name).__module__ == "backend.services.training_calendar"
    assert not hasattr(routes, "planned_sessions") and not hasattr(routes, "training_params")
