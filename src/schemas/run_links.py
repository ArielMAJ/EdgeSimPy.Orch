from pydantic import BaseModel, HttpUrl


class RunLinks(BaseModel):
    """Short-lived links the simulator uses to read the input and save the results."""

    input_url: HttpUrl
    trace_upload_url: HttpUrl
    metrics_upload_url: HttpUrl
