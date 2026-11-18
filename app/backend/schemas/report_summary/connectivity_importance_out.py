"""Report section: connectivity (edge) importance."""

from pydantic import BaseModel

from .top_connection_out import TopConnectionOut


class ConnectivityImportanceOut(BaseModel):
    top_connections: list[TopConnectionOut]
