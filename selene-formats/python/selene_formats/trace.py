"""Python models and compatibility adapters for the Selene trace protocol."""

import copy
import json
import math
import re
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Annotated, Any, Literal, TypeAlias

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    TypeAdapter,
    WithJsonSchema,
    field_validator,
    model_serializer,
)
from pydantic_core import core_schema
from typing_extensions import TypeAliasType

SCHEMA_VERSION: Literal["0.2.0"] = "0.2.0"
MAX_UINT64 = 2**64 - 1
MAX_SAFE_INTEGER = 2**53 - 1
# Final-character sets enforce zero unused bits for one- and two-byte tails.
BASE64URL_PATTERN = (
    r"^(?:[A-Za-z0-9_-]{4})*(?:[A-Za-z0-9_-][AQgw](?:==)?|"
    r"[A-Za-z0-9_-]{2}[AEIMQUYcgkosw048]=?)?"
    r"(?![\s\S])"
)


class _UInt64HexString:
    @classmethod
    def __get_pydantic_core_schema__(
        cls, _source_type: Any, _handler: Any
    ) -> core_schema.CoreSchema:
        hex_string_schema = core_schema.no_info_after_validator_function(
            cls._parse_hex_string,
            core_schema.str_schema(pattern=r"^0x(0|[1-9A-F][0-9A-F]{0,15})$"),
        )
        return core_schema.json_or_python_schema(
            json_schema=hex_string_schema,
            python_schema=core_schema.union_schema(
                [
                    core_schema.int_schema(strict=True, ge=0, le=MAX_UINT64),
                    hex_string_schema,
                ]
            ),
            serialization=core_schema.plain_serializer_function_ser_schema(
                lambda value: f"0x{value:X}",
                return_schema=core_schema.str_schema(),
                when_used="json",
            ),
        )

    @staticmethod
    def _parse_hex_string(value: str) -> int:
        parsed = int(value, 16)
        if parsed > MAX_UINT64:
            raise ValueError(
                "value must not exceed the maximum unsigned 64-bit integer"
            )
        return parsed

    @classmethod
    def __get_pydantic_json_schema__(cls, schema: Any, handler: Any) -> dict[str, Any]:
        json_schema = handler(schema)
        json_schema["format"] = "uint64-hex"
        json_schema["pattern"] = r"^0x(0|[1-9A-F][0-9A-F]{0,15})(?![\s\S])"
        return json_schema


UInt64HexString = Annotated[int, _UInt64HexString]
JsonSafeUInt = Annotated[int, Field(strict=True, ge=0, le=MAX_SAFE_INTEGER)]
JsonSafeInt = Annotated[
    int, Field(strict=True, ge=-MAX_SAFE_INTEGER, le=MAX_SAFE_INTEGER)
]


def _validate_float(value: float) -> float:
    if not math.isfinite(value) or (
        value.is_integer() and abs(value) > MAX_SAFE_INTEGER
    ):
        raise ValueError(
            "integer-valued numbers must be within JavaScript's safe range"
        )
    return value


JsonSafeFloat = Annotated[
    float,
    Field(strict=True),
    AfterValidator(_validate_float),
    WithJsonSchema(
        {
            "type": "number",
            "anyOf": [
                {"not": {"type": "integer"}},
                {"minimum": -MAX_SAFE_INTEGER, "maximum": MAX_SAFE_INTEGER},
            ],
        }
    ),
]
StrictBool = Annotated[bool, Field(strict=True)]

__all__ = [
    "MAX_SAFE_INTEGER",
    "SCHEMA_VERSION",
    "AbstractEvent",
    "CustomEvent",
    "CustomPayload",
    "ErrorModelSource",
    "Event",
    "EventRecord",
    "GateEvent",
    "KeyValuePairPayload",
    "MeasurementEvent",
    "MeasurementType",
    "FutureResultValue",
    "FutureReadEvent",
    "FutureResultEvent",
    "OpaquePayload",
    "PredicateResult",
    "ResetEvent",
    "RuntimeSource",
    "SimulatorSource",
    "Source",
    "Trace",
    "TraceData",
    "TraceDocument",
    "Traces",
    "UserProgramSource",
    "parse_trace",
    "parse_trace_document",
    "parse_trace_document_json",
    "parse_trace_json",
]


class PredicateResult(BaseModel):
    predicate: str
    result: StrictBool


class UserProgramSource(BaseModel):
    kind: Literal["UserProgram"] = "UserProgram"
    index: JsonSafeUInt


class RuntimeSource(BaseModel):
    kind: Literal["Runtime"] = "Runtime"
    start_time: JsonSafeUInt
    end_time: JsonSafeUInt


class ErrorModelSource(BaseModel):
    kind: Literal["ErrorModel"] = "ErrorModel"
    index: JsonSafeUInt


class SimulatorSource(BaseModel):
    kind: Literal["Simulator"] = "Simulator"
    index: JsonSafeUInt
    duration_ns: JsonSafeUInt


class AbstractEvent(BaseModel):
    model_config = ConfigDict(
        use_enum_values=True,
        extra="ignore",
        # Pydantic's "base64" bytes codec serializes using the URL-safe alphabet.
        ser_json_bytes="base64",
        val_json_bytes="base64",
    )


class GateEvent(AbstractEvent):
    kind: Literal["Gate"] = "Gate"
    qubits: list[JsonSafeUInt] = Field(default_factory=list)
    gate_name: str
    params: list[JsonSafeFloat | JsonSafeInt | StrictBool] = Field(default_factory=list)
    predicates: list[PredicateResult] = Field(default_factory=list)


MeasurementType = Annotated[str, Field(strict=True, min_length=1)]
if TYPE_CHECKING:
    FutureResultValue: TypeAlias = (
        str
        | int
        | float
        | bool
        | None
        | list["FutureResultValue"]
        | dict[str, "FutureResultValue"]
    )
else:
    FutureResultValue = TypeAliasType(
        "FutureResultValue",
        Annotated[str, Field(strict=True)]
        | JsonSafeInt
        | JsonSafeFloat
        | StrictBool
        | None
        | Annotated[list["FutureResultValue"], Field(strict=True)]
        | Annotated[
            dict[Annotated[str, Field(strict=True)], "FutureResultValue"],
            Field(strict=True),
        ],
    )


class MeasurementEvent(AbstractEvent):
    kind: Literal["Measurement"] = "Measurement"
    qubit: JsonSafeUInt
    measurement_type: MeasurementType = "Standard"
    result_id: JsonSafeUInt | None = None


class FutureReadEvent(AbstractEvent):
    kind: Literal["FutureRead"] = "FutureRead"
    result_id: JsonSafeUInt


class FutureResultEvent(AbstractEvent):
    kind: Literal["FutureResult"] = "FutureResult"
    result_id: JsonSafeUInt
    outcome: FutureResultValue


class ResetEvent(AbstractEvent):
    kind: Literal["Reset"] = "Reset"
    qubit: JsonSafeUInt


class OpaquePayload(AbstractEvent):
    kind: Literal["OpaquePayload"] = "OpaquePayload"
    tag: UInt64HexString
    data: bytes = Field(json_schema_extra={"pattern": BASE64URL_PATTERN})

    @field_validator("data", mode="before")
    @classmethod
    def validate_base64url_alphabet(cls, value: Any) -> Any:
        # Native bytes are already decoded; strings must use the wire alphabet.
        if isinstance(value, str) and re.fullmatch(BASE64URL_PATTERN, value) is None:
            raise ValueError("expected URL-safe Base64 data")
        return value


class KeyValuePairPayload(AbstractEvent):
    kind: Literal["KeyValuePairPayload"] = "KeyValuePairPayload"
    data: dict[
        str,
        str
        | JsonSafeInt
        | JsonSafeFloat
        | StrictBool
        | list[JsonSafeInt]
        | list[JsonSafeFloat]
        | list[str]
        | list[StrictBool],
    ]


CustomPayload = Annotated[
    OpaquePayload | KeyValuePairPayload,
    Field(discriminator="kind"),
]


class CustomEvent(AbstractEvent):
    kind: Literal["Custom"] = "Custom"
    payload: CustomPayload


Event = Annotated[
    GateEvent
    | MeasurementEvent
    | FutureReadEvent
    | FutureResultEvent
    | ResetEvent
    | CustomEvent,
    Field(discriminator="kind"),
]
Source = Annotated[
    UserProgramSource | RuntimeSource | ErrorModelSource | SimulatorSource,
    Field(discriminator="kind"),
]


class EventRecord(BaseModel):
    source: Source
    event: Event


_EVENT_RECORDS_ADAPTER = TypeAdapter(list[EventRecord])


def _is_not_custom_event(record: EventRecord) -> bool:
    return not isinstance(record.event, CustomEvent)


def _is_not_opaque_custom_event(record: EventRecord) -> bool:
    return not (
        isinstance(record.event, CustomEvent)
        and isinstance(record.event.payload, OpaquePayload)
    )


def _is_runtime_event(record: EventRecord) -> bool:
    return isinstance(record.source, RuntimeSource)


def _is_user_program_event(record: EventRecord) -> bool:
    return isinstance(record.source, UserProgramSource)


def _is_error_model_event(record: EventRecord) -> bool:
    return isinstance(record.source, ErrorModelSource)


def _is_simulator_event(record: EventRecord) -> bool:
    return isinstance(record.source, SimulatorSource)


class TraceData(BaseModel):
    """The unversioned contents of one emulation trace."""

    model_config = ConfigDict(extra="forbid")

    shot: JsonSafeUInt | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    events: list[EventRecord] = Field(default_factory=list)

    @model_serializer(mode="wrap")
    def _serialize(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        TraceData.model_validate(
            {
                "shot": self.shot,
                "events": _EVENT_RECORDS_ADAPTER.dump_python(
                    self.events, warnings=False
                ),
            }
        )
        return handler(self)


_TRACE_DATA_LIST_ADAPTER = TypeAdapter(list[TraceData])


class Trace(BaseModel):
    """A serializable Selene trace conforming to protocol version 0.2.0."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["0.2.0"]
    shot: JsonSafeUInt | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    events: list[EventRecord] = Field(default_factory=list)

    @model_serializer(mode="wrap")
    def _serialize(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        Trace.model_validate(
            {
                "schema_version": self.schema_version,
                "shot": self.shot,
                "events": _EVENT_RECORDS_ADAPTER.dump_python(
                    self.events, warnings=False
                ),
            }
        )
        return handler(self)

    def add_runtime_event(self, event: Event, start_time_ns: int, end_time_ns: int):
        self.events.append(
            EventRecord(
                source=RuntimeSource(
                    start_time=start_time_ns,
                    end_time=end_time_ns,
                ),
                event=event,
            )
        )

    def add_user_program_event(self, event: Event, index: int):
        self.events.append(
            EventRecord(
                source=UserProgramSource(index=index),
                event=event,
            )
        )

    def add_error_model_event(self, event: Event, index: int):
        self.events.append(
            EventRecord(
                source=ErrorModelSource(index=index),
                event=event,
            )
        )

    def add_simulator_event(self, event: Event, index: int, duration_ns: int):
        self.events.append(
            EventRecord(
                source=SimulatorSource(index=index, duration_ns=duration_ns),
                event=event,
            )
        )

    def filter(self, predicate: Callable[[EventRecord], bool]) -> "Trace":
        return type(self)(
            schema_version=SCHEMA_VERSION,
            shot=self.shot,
            events=list(filter(predicate, self.events)),
        )

    def strip_custom_events(self) -> "Trace":
        return self.filter(_is_not_custom_event)

    def strip_opaque_custom_events(self) -> "Trace":
        return self.filter(_is_not_opaque_custom_event)

    def get_runtime_trace(self) -> "Trace":
        return self.filter(_is_runtime_event)

    def get_user_program_trace(self) -> "Trace":
        return self.filter(_is_user_program_event)

    def get_error_model_trace(self) -> "Trace":
        return self.filter(_is_error_model_event)

    def get_simulator_trace(self) -> "Trace":
        return self.filter(_is_simulator_event)

    def clear_simulator_perf_timing(self) -> "Trace":
        """Return a copy with simulator event durations set to zero."""
        return type(self)(
            schema_version=SCHEMA_VERSION,
            shot=self.shot,
            events=[
                EventRecord(
                    source=(
                        SimulatorSource(index=record.source.index, duration_ns=0)
                        if isinstance(record.source, SimulatorSource)
                        else record.source.model_copy(deep=True)
                    ),
                    event=record.event.model_copy(deep=True),
                )
                for record in self.events
            ],
        )


class Traces(BaseModel):
    """A versioned collection of trace data."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["0.2.0"]
    traces: list[TraceData]

    @model_serializer(mode="wrap")
    def _serialize(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        Traces.model_validate(
            {
                "schema_version": self.schema_version,
                "traces": _TRACE_DATA_LIST_ADAPTER.dump_python(
                    self.traces, warnings=False
                ),
            }
        )
        return handler(self)

    def filter(self, predicate: Callable[[EventRecord], bool]) -> "Traces":
        """Return a collection containing only events matching the predicate."""
        return type(self)(
            schema_version=SCHEMA_VERSION,
            traces=[
                TraceData(
                    shot=trace.shot,
                    events=list(filter(predicate, trace.events)),
                )
                for trace in self.traces
            ],
        )

    def strip_custom_events(self) -> "Traces":
        """Return a collection without custom events."""
        return self.filter(_is_not_custom_event)

    def strip_opaque_custom_events(self) -> "Traces":
        """Return a collection without opaque custom events."""
        return self.filter(_is_not_opaque_custom_event)

    def get_runtime_trace(self) -> "Traces":
        """Return a collection containing runtime events."""
        return self.filter(_is_runtime_event)

    def get_user_program_trace(self) -> "Traces":
        """Return a collection containing user-program events."""
        return self.filter(_is_user_program_event)

    def get_error_model_trace(self) -> "Traces":
        """Return a collection containing error-model events."""
        return self.filter(_is_error_model_event)

    def get_simulator_trace(self) -> "Traces":
        """Return a collection containing simulator events."""
        return self.filter(_is_simulator_event)


TraceDocument = Trace | Traces
_TRACE_DOCUMENT_ADAPTER = TypeAdapter(TraceDocument)


def _upgrade_legacy_trace(value: Mapping[str, Any]) -> dict[str, Any]:
    upgraded = copy.deepcopy(dict(value))
    if "traces" in upgraded:
        raise ValueError("versionless trace collections are not supported")
    _check_previous_events(upgraded)
    upgraded["schema_version"] = SCHEMA_VERSION

    for record in upgraded.get("events", []):
        if not isinstance(record, dict):
            continue
        event = record.get("event")
        if not isinstance(event, dict) or event.get("kind") != "Custom":
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict) or payload.get("kind") != "OpaquePayload":
            continue
        tag = payload.get("tag")
        if isinstance(tag, bool) or not isinstance(tag, int):
            raise ValueError("legacy OpaquePayload.tag must be a JSON integer")
        if not 0 <= tag <= MAX_UINT64:
            raise ValueError(
                "legacy OpaquePayload.tag must be an unsigned 64-bit integer"
            )
        payload["tag"] = f"0x{tag:X}"
        data = payload.get("data")
        if isinstance(data, str):
            payload["data"] = data.replace("+", "-").replace("/", "_")

    return {
        "schema_version": SCHEMA_VERSION,
        "events": upgraded.get("events", []),
    }


def _check_previous_events(document: Mapping[str, Any]) -> None:
    documents = document.get("traces", [document])
    if not isinstance(documents, list):
        return
    for trace in documents:
        if not isinstance(trace, Mapping) or not isinstance(
            trace.get("events", []), list
        ):
            continue
        for record in trace.get("events", []):
            if (
                isinstance(record, Mapping)
                and isinstance(record.get("event"), Mapping)
                and record["event"].get("kind") in ("FutureRead", "FutureResult")
            ):
                raise ValueError(
                    "FutureRead and FutureResult require trace schema 0.2.0"
                )


def _upgrade_version(document: dict[str, Any]) -> dict[str, Any]:
    if document.get("schema_version") == "0.1.0":
        _check_previous_events(document)
        document = copy.deepcopy(document)
        document["schema_version"] = SCHEMA_VERSION
    return document


def parse_trace(value: Any) -> Trace:
    """Parse a JSON-compatible current or versionless legacy trace value.

    Versionless legacy documents are upgraded to the current in-memory model.
    """
    if not isinstance(value, Mapping):
        raise TypeError("trace document must be a JSON object")

    document = dict(value)
    if "schema_version" not in document:
        document = _upgrade_legacy_trace(document)

    document = _upgrade_version(document)
    return Trace.model_validate_json(json.dumps(document))


def parse_trace_json(data: str | bytes | bytearray) -> Trace:
    """Parse current or versionless legacy trace JSON without losing integers."""
    return parse_trace(json.loads(data))


def parse_trace_document(value: Any) -> TraceDocument:
    """Parse a current trace or trace collection, or a legacy singular trace."""
    if not isinstance(value, Mapping):
        raise TypeError("trace document must be a JSON object")

    document = dict(value)
    if "schema_version" not in document:
        return parse_trace(document)

    return _TRACE_DOCUMENT_ADAPTER.validate_json(json.dumps(_upgrade_version(document)))


def parse_trace_document_json(data: str | bytes | bytearray) -> TraceDocument:
    """Parse current trace-document JSON or versionless legacy trace JSON."""
    return parse_trace_document(json.loads(data))
