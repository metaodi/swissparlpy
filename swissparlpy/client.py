import logging
import requests
from . import errors
from .backends import ODataBackend, OpenParlDataBackend, GeverBackend
from .backends import BaseBackend, BaseResponse
from typing import Optional, Union, Callable, Any, Literal

BackendName = Literal[
    "odata",
    "openparldata",
    "gever",
    "gever_canton_zurich",
    "gever_city_zurich",
]

# maps a backend name to the Gever instance it uses
GEVER_INSTANCES = {
    "gever": "canton_zurich",
    "gever_canton_zurich": "canton_zurich",
    "gever_city_zurich": "city_zurich",
}

try:
    import pandas as pd

    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

log = logging.getLogger(__name__)


class SwissParlClient(object):
    def __init__(
        self,
        session: Optional[requests.Session] = None,
        backend: Optional[Union[BaseBackend, BackendName]] = None,
        normalize_null_dates: Optional[bool] = None,
    ) -> None:
        """Client to query a backend

        :param session: requests session to use for all requests
        :param backend: name of a backend or a backend object
        :param normalize_null_dates: return None for placeholder dates like
            1753-01-01 or 9999-12-31 (default: True). A backend object has its
            own setting, so it can't be combined with this parameter.
        """
        if isinstance(backend, BaseBackend) and normalize_null_dates is not None:
            raise errors.SwissParlError(
                "normalize_null_dates can't be combined with a backend object, "
                "pass it to the constructor of the backend instead."
            )
        normalize = normalize_null_dates is not False

        if isinstance(backend, BaseBackend):
            self.backend = backend
        elif backend == "openparldata":
            # this API returns a real null for a missing date
            self.backend = OpenParlDataBackend(session)
        elif backend in GEVER_INSTANCES:
            self.backend = GeverBackend(
                session,
                instance=GEVER_INSTANCES[str(backend)],
                normalize_null_dates=normalize,
            )
        else:
            # Default to OData backend for backward compatibility
            self.backend = ODataBackend(session, normalize_null_dates=normalize)

    def get_tables(self) -> list[str]:
        return self.backend.get_tables()

    def get_variables(self, table: str) -> list[str]:
        return self.backend.get_variables(table)

    def get_overview(self) -> dict[str, list[str]]:
        tables = self.get_tables()
        return {t: self.get_variables(t) for t in tables}

    def get_glimpse(self, table: str, rows: int = 5) -> "SwissParlResponse":
        backend_response = self.backend.get_glimpse(table, rows)
        return SwissParlResponse(backend_response)

    def get_data(
        self, table: str, filter: Union[str, Callable, None] = None, **kwargs: Any
    ) -> "SwissParlResponse":
        backend_response = self.backend.get_data(table, filter, **kwargs)
        return SwissParlResponse(backend_response)


class SwissParlResponse(object):
    """Wrapper for backend responses that provides a unified interface"""

    def __init__(self, backend_response: BaseResponse) -> None:
        # Delegate to the backend response object
        self._backend_response = backend_response

    @property
    def count(self) -> int:
        return len(self._backend_response)

    @property
    def _records_loaded_count(self) -> int:
        return self._backend_response._records_loaded_count

    @property
    def variables(self) -> list[str]:
        return self._backend_response.variables

    def __len__(self) -> int:
        return len(self._backend_response)

    def __iter__(self) -> Any:
        return iter(self._backend_response)

    def __getitem__(self, key: Union[int, slice]) -> object:
        return self._backend_response[key]

    def to_dataframe(self) -> "pd.DataFrame":
        if not PANDAS_AVAILABLE:
            raise ImportError(
                "pandas is not installed. Install it with "
                "'pip install pandas' to use to_dataframe()."
            )
        # Convert backend response to dict list then to DataFrame
        data_list = self._backend_response.to_dict_list()
        df: "pd.DataFrame" = pd.DataFrame(data_list)
        return df

    def explode(
        self, field: str, parent_columns: Optional[list[str]] = None
    ) -> "pd.DataFrame":
        """Explode a repeatable field into its own DataFrame

        Only backends with nested records support this, i.e. the Gever
        backend (see `GeverResponse.explode`).
        """
        explode = getattr(self._backend_response, "explode", None)
        if explode is None:
            raise errors.SwissParlError(
                f"{type(self._backend_response).__name__} does not have "
                "nested fields, so there is nothing to explode."
            )
        df: "pd.DataFrame" = explode(field, parent_columns)
        return df
