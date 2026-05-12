from __future__ import annotations

import pytest

from halo.exceptions import (
    BadRequestError,
    ConflictError,
    DuplicateError,
    ForbiddenError,
    HaloError,
    NotFoundError,
    ServiceUnavailableError,
)


class TestHaloErrorBase:
    def test_is_exception(self) -> None:
        err = HaloError("something went wrong")
        assert isinstance(err, Exception)

    def test_message_attribute(self) -> None:
        err = HaloError("something went wrong")
        assert err.message == "something went wrong"

    def test_str_is_message(self) -> None:
        err = HaloError("something went wrong")
        assert str(err) == "something went wrong"

    def test_default_http_status(self) -> None:
        assert HaloError.http_status == 500

    def test_default_code(self) -> None:
        assert HaloError.code == "INTERNAL_ERROR"


class TestNotFoundError:
    def test_http_status(self) -> None:
        assert NotFoundError.http_status == 404

    def test_code(self) -> None:
        assert NotFoundError.code == "NOT_FOUND"

    def test_is_halo_error(self) -> None:
        err = NotFoundError("Resource not found")
        assert isinstance(err, HaloError)

    def test_message(self) -> None:
        err = NotFoundError("Appointment abc not found")
        assert err.message == "Appointment abc not found"

    def test_raised_and_caught(self) -> None:
        with pytest.raises(NotFoundError) as exc_info:
            raise NotFoundError("Employee not found")
        assert exc_info.value.http_status == 404
        assert exc_info.value.code == "NOT_FOUND"


class TestConflictError:
    def test_http_status(self) -> None:
        assert ConflictError.http_status == 409

    def test_code(self) -> None:
        assert ConflictError.code == "CONFLICT"

    def test_is_halo_error(self) -> None:
        err = ConflictError("Time slot conflict")
        assert isinstance(err, HaloError)


class TestDuplicateError:
    def test_http_status(self) -> None:
        assert DuplicateError.http_status == 409

    def test_code(self) -> None:
        assert DuplicateError.code == "CONFLICT"

    def test_is_halo_error(self) -> None:
        err = DuplicateError("Email already exists")
        assert isinstance(err, HaloError)


class TestForbiddenError:
    def test_http_status(self) -> None:
        assert ForbiddenError.http_status == 403

    def test_code(self) -> None:
        assert ForbiddenError.code == "FORBIDDEN"

    def test_is_halo_error(self) -> None:
        err = ForbiddenError("Access denied")
        assert isinstance(err, HaloError)


class TestBadRequestError:
    def test_http_status(self) -> None:
        assert BadRequestError.http_status == 400

    def test_code(self) -> None:
        assert BadRequestError.code == "BAD_REQUEST"

    def test_is_halo_error(self) -> None:
        err = BadRequestError("Invalid input")
        assert isinstance(err, HaloError)


class TestServiceUnavailableError:
    def test_http_status(self) -> None:
        assert ServiceUnavailableError.http_status == 503

    def test_code(self) -> None:
        assert ServiceUnavailableError.code == "SERVICE_UNAVAILABLE"

    def test_is_halo_error(self) -> None:
        err = ServiceUnavailableError("Meta not configured")
        assert isinstance(err, HaloError)


class TestPolymorphism:
    def test_catch_as_halo_error(self) -> None:
        """Subclasses can all be caught as HaloError."""
        errors: list[HaloError] = [
            NotFoundError("not found"),
            ConflictError("conflict"),
            DuplicateError("duplicate"),
            ForbiddenError("forbidden"),
            BadRequestError("bad request"),
            ServiceUnavailableError("unavailable"),
        ]
        for err in errors:
            with pytest.raises(HaloError):
                raise err

    def test_each_error_has_correct_http_status(self) -> None:
        expected = [
            (NotFoundError, 404),
            (ConflictError, 409),
            (DuplicateError, 409),
            (ForbiddenError, 403),
            (BadRequestError, 400),
            (ServiceUnavailableError, 503),
        ]
        for cls, status in expected:
            assert cls.http_status == status, f"{cls.__name__} should have http_status={status}"
