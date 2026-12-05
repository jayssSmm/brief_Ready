"""API error type matching the section 3 contract:
{"error": {"code": "...", "message": "..."}}"""


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message

    def to_body(self) -> dict:
        return {"error": {"code": self.code, "message": self.message}}


def input_too_short(min_len: int) -> ApiError:
    return ApiError(400, "INPUT_TOO_SHORT",
                    f"Please paste at least {min_len} characters of the client's request.")


def input_too_long(max_len: int) -> ApiError:
    return ApiError(413, "INPUT_TOO_LONG",
                    f"That request is too long. The limit is {max_len} characters.")