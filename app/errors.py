class AppError(Exception):
    status_code = 400


class NotFound(AppError):
    status_code = 404
