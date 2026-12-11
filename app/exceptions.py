class CustomExceptionA(Exception):
    error_type = "CustomAError"

    def __init__(self, message="Custom A error", status_code=409):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class CustomExceptionB(Exception):
    error_type = "CustomBError"

    def __init__(self, message="Custom B error", status_code=404):
        self.message = message
        self.status_code = status_code
        super().__init__(message)
