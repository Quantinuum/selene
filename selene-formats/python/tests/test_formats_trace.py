import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError
from selene_formats.trace import (
    MAX_SAFE_INTEGER,
    SCHEMA_VERSION,
    CustomEvent,
    ErrorModelSource,
    EventRecord,
    GateEvent,
    KeyValuePairPayload,
    MeasurementEvent,
    OpaquePayload,
    ResetEvent,
    RuntimeSource,
    SimulatorSource,
    Trace,
    TraceData,
    Traces,
    UserProgramSource,
    parse_trace,
    parse_trace_document,
    parse_trace_document_json,
    parse_trace_json,
)


def test_trace_serializes_its_protocol_version():
    trace = Trace(
        schema_version=SCHEMA_VERSION,
        events=[],
    )

    assert json.loads(trace.model_dump_json()) == {
        "schema_version": SCHEMA_VERSION,
        "events": [],
    }


def test_trace_json_roundtrip_preserves_floating_point_precision():
    example = Path(__file__).parents[2] / "examples" / "trace" / "floating-point.json"
    trace = parse_trace_json(example.read_text())
    serialized = trace.model_dump_json()

    assert re.search(r'"params"\s*:\s*\[\s*1\.2082818773949187\s*\]', serialized)


def test_trace_requires_a_supported_protocol_version():
    with pytest.raises(ValidationError):
        Trace(events=[])


def test_traces_versions_unversioned_trace_data_once():
    document = Traces(
        schema_version=SCHEMA_VERSION,
        traces=[TraceData(events=[])],
    )

    assert json.loads(document.model_dump_json()) == {
        "schema_version": SCHEMA_VERSION,
        "traces": [{"events": []}],
    }


def test_trace_document_parser_accepts_both_document_shapes():
    singular = parse_trace_document({"schema_version": SCHEMA_VERSION, "events": []})
    collection = parse_trace_document_json(
        json.dumps(
            {
                "schema_version": SCHEMA_VERSION,
                "traces": [{"events": []}],
            }
        )
    )

    assert isinstance(singular, Trace)
    assert isinstance(collection, Traces)


def test_trace_document_parser_rejects_a_versionless_collection():
    with pytest.raises(ValueError, match="versionless trace collections"):
        parse_trace_document({"traces": []})


@pytest.mark.parametrize("collection", [False, True])
@pytest.mark.parametrize(
    ("method", "expected"),
    [
        ("filter", [("UserProgram", "Gate")]),
        ("strip_custom_events", [("UserProgram", "Gate"), ("Simulator", "Reset")]),
        (
            "strip_opaque_custom_events",
            [
                ("UserProgram", "Gate"),
                ("ErrorModel", "Custom"),
                ("Simulator", "Reset"),
            ],
        ),
        ("get_runtime_trace", [("Runtime", "Custom")]),
        ("get_user_program_trace", [("UserProgram", "Gate")]),
        ("get_error_model_trace", [("ErrorModel", "Custom")]),
        ("get_simulator_trace", [("Simulator", "Reset")]),
    ],
)
def test_trace_filters_preserve_shape_and_original(collection, method, expected):
    events = [
        EventRecord(
            source=UserProgramSource(index=0),
            event=GateEvent(gate_name="H", qubits=[0]),
        ),
        EventRecord(
            source=RuntimeSource(start_time=1, end_time=2),
            event=CustomEvent(payload=OpaquePayload(tag=1, data=b"")),
        ),
        EventRecord(
            source=ErrorModelSource(index=2),
            event=CustomEvent(payload=KeyValuePairPayload(data={"name": "test"})),
        ),
        EventRecord(
            source=SimulatorSource(index=3, duration_ns=4),
            event=ResetEvent(qubit=0),
        ),
    ]
    if collection:
        document = Traces(
            schema_version=SCHEMA_VERSION,
            traces=[TraceData(shot=7, events=events), TraceData()],
        )
    else:
        document = Trace(schema_version=SCHEMA_VERSION, shot=7, events=events)
    original = document.model_copy(deep=True)
    result = (
        document.filter(lambda record: record.event.kind == "Gate")
        if method == "filter"
        else getattr(document, method)()
    )
    result_events = result.traces[0].events if collection else result.events

    assert result.schema_version == SCHEMA_VERSION
    assert (result.traces[0].shot if collection else result.shot) == 7
    assert [
        (record.source.kind, record.event.kind) for record in result_events
    ] == expected
    assert result_events is not (
        document.traces[0].events if collection else document.events
    )
    if collection:
        assert len(result.traces) == 2
        assert result.traces[0] is not document.traces[0]
        assert result.traces[1].shot is None
        assert result.traces[1].events == []
        assert result.traces[1] is not document.traces[1]
    assert parse_trace_document_json(result.model_dump_json()) == result

    assert document == original


def test_trace_requires_source_and_event_discriminators():
    with pytest.raises(ValidationError):
        Trace.model_validate(
            {
                "schema_version": SCHEMA_VERSION,
                "events": [
                    {
                        "source": {"start_time": 0, "end_time": 1},
                        "event": {"gate_name": "H"},
                    }
                ],
            }
        )


@pytest.mark.parametrize(
    ("model", "value"),
    [
        (UserProgramSource, {"index": -1}),
        (RuntimeSource, {"start_time": -1, "end_time": 0}),
        (RuntimeSource, {"start_time": 0, "end_time": -1}),
        (ErrorModelSource, {"index": -1}),
        (SimulatorSource, {"index": -1, "duration_ns": 0}),
        (SimulatorSource, {"index": 0, "duration_ns": -1}),
        (GateEvent, {"gate_name": "H", "qubits": [-1]}),
        (MeasurementEvent, {"qubit": -1}),
        (ResetEvent, {"qubit": -1}),
        (OpaquePayload, {"tag": -1, "data": b"trace"}),
    ],
)
def test_unsigned_trace_values_reject_negative_integers(model, value):
    with pytest.raises(ValidationError):
        model.model_validate(value)


@pytest.mark.parametrize("value", [True, 1.0])
def test_unsigned_trace_values_require_integers(value):
    with pytest.raises(ValidationError):
        UserProgramSource(index=value)


def test_opaque_payload_round_trips_base64url():
    payload = OpaquePayload.model_validate_json(
        json.dumps({"kind": "OpaquePayload", "tag": "0x1", "data": "-_8="})
    )

    assert payload.data == b"\xfb\xff"
    serialized = payload.model_dump_json()
    assert json.loads(serialized)["data"] == "-_8="
    assert OpaquePayload.model_validate_json(serialized) == payload
    assert OpaquePayload(tag=1, data=b"\xfb\xff").model_dump_json() == serialized


@pytest.mark.parametrize("encoded", ["+w==", "/w==", "+/8="])
def test_current_payload_rejects_standard_base64(encoded):
    payload = {"kind": "OpaquePayload", "tag": "0x1", "data": encoded}
    with pytest.raises(ValidationError):
        OpaquePayload.model_validate(payload)
    with pytest.raises(ValidationError):
        OpaquePayload.model_validate_json(json.dumps(payload))


@pytest.mark.parametrize("encoded", ["-_8=", "+/8="])
def test_legacy_base64_is_normalized_only_during_upgrade(encoded):
    document = {
        "events": [
            {
                "source": {"kind": "UserProgram", "index": 0},
                "event": {
                    "kind": "Custom",
                    "payload": {
                        "kind": "OpaquePayload",
                        "tag": 1,
                        "data": encoded,
                    },
                },
            }
        ]
    }
    parsed = parse_trace_json(json.dumps(document))
    assert parsed == parse_trace(document)
    assert parsed.events[0].event.payload.data == b"\xfb\xff"
    output = json.loads(parsed.model_dump_json())
    assert output["events"][0]["event"]["payload"]["data"] == "-_8="
    assert parse_trace_json(json.dumps(output)) == parsed
    assert document["events"][0]["event"]["payload"]["data"] == encoded

    output["events"][0]["event"]["payload"]["data"] = "+/8="
    with pytest.raises(ValidationError):
        parse_trace_json(json.dumps(output))
    with pytest.raises(ValidationError):
        parse_trace_document(
            {
                "schema_version": SCHEMA_VERSION,
                "traces": [{"events": output["events"]}],
            }
        )


@pytest.mark.parametrize("tag", [0, 1, 0x11A12517, 11616494188317837126, 2**64 - 1])
def test_opaque_payload_serializes_its_uint64_tag_as_a_hexadecimal_string(tag):
    payload = OpaquePayload(tag=tag, data=b"trace")

    assert payload.tag == tag
    assert json.loads(payload.model_dump_json())["tag"] == f"0x{tag:X}"
    assert (
        OpaquePayload.model_validate_json(
            json.dumps(
                {"kind": "OpaquePayload", "tag": f"0x{tag:X}", "data": "dHJhY2U="}
            )
        ).tag
        == tag
    )
    assert (
        OpaquePayload.model_validate(
            {"kind": "OpaquePayload", "tag": f"0x{tag:X}", "data": "dHJhY2U="}
        ).tag
        == tag
    )


@pytest.mark.parametrize(
    "tag",
    [0, "-1", "1", "0x01", "0xabcdef", "0X1", "0x", "0x1\n", "0x10000000000000000"],
)
def test_opaque_payload_rejects_noncanonical_uint64_json_tags(tag):
    with pytest.raises(ValidationError):
        OpaquePayload.model_validate_json(
            json.dumps({"kind": "OpaquePayload", "tag": tag, "data": "dHJhY2U="})
        )


def test_safe_unsigned_trace_fields_serialize_as_json_integers():
    trace = Trace(
        schema_version=SCHEMA_VERSION,
        events=[
            {
                "source": {"kind": "Runtime", "start_time": 0, "end_time": 1},
                "event": {"kind": "Gate", "gate_name": "H", "qubits": [0, 1]},
            }
        ],
    )

    serialized = json.loads(trace.model_dump_json())
    assert serialized["events"][0] == {
        "source": {"kind": "Runtime", "start_time": 0, "end_time": 1},
        "event": {
            "kind": "Gate",
            "qubits": [0, 1],
            "gate_name": "H",
            "params": [],
            "predicates": [],
        },
    }


@pytest.mark.parametrize("value", [-1, MAX_SAFE_INTEGER + 1])
def test_safe_unsigned_trace_fields_enforce_javascript_range(value):
    with pytest.raises(ValidationError):
        UserProgramSource(index=value)


def test_versionless_legacy_trace_is_upgraded():
    trace = parse_trace(
        {
            "events": [
                {
                    "source": {"kind": "UserProgram", "index": 0},
                    "event": {"kind": "Measurement", "qubit": 1},
                }
            ]
        }
    )

    assert trace.schema_version == SCHEMA_VERSION
    assert trace.events[0].source == UserProgramSource(index=0)
    assert trace.events[0].event == MeasurementEvent(qubit=1)


def test_legacy_json_preserves_a_numeric_uint64_opaque_payload_tag():
    example_path = Path(__file__).parents[2] / "examples" / "trace" / "legacy.json"
    trace = parse_trace_json(example_path.read_text())

    assert trace.schema_version == SCHEMA_VERSION
    assert isinstance(trace.events[1].event.payload, OpaquePayload)
    assert trace.events[1].event.payload.tag == 11616494188317837126
    assert (
        json.loads(trace.model_dump_json())["events"][1]["event"]["payload"]["tag"]
        == "0xA13613EADE130746"
    )


@pytest.mark.parametrize("example_name", ["minimal.json", "all-event-types.json"])
def test_examples_conform_to_python_model(example_name: str):
    example_path = Path(__file__).parents[2] / "examples" / "trace" / example_name
    trace = Trace.model_validate_json(example_path.read_text())

    assert trace.schema_version == SCHEMA_VERSION
    if example_name == "minimal.json":
        assert trace.events[0].source == UserProgramSource(index=0)
        assert trace.events[0].event == GateEvent(
            gate_name="RXY", qubits=[0], params=[0.5, 0]
        )


@pytest.mark.parametrize("shot", [None, 0, 7, 2**53 - 1])
def test_shot_round_trip_and_filters(shot):
    from selene_formats.trace import parse_trace_document, parse_trace_json

    trace = Trace(schema_version=SCHEMA_VERSION, shot=shot)
    serialized = trace.model_dump(mode="json")
    assert ("shot" in serialized) == (shot is not None)
    assert parse_trace_json(trace.model_dump_json()).shot == shot
    trace_methods = [
        "strip_custom_events",
        "strip_opaque_custom_events",
        "get_runtime_trace",
        "get_user_program_trace",
        "get_error_model_trace",
        "get_simulator_trace",
        "clear_simulator_perf_timing",
    ]
    for method in trace_methods:
        filtered = getattr(trace, method)()
        assert filtered.shot == shot
    data = TraceData(shot=shot)
    collection = Traces(schema_version=SCHEMA_VERSION, traces=[data])
    assert (
        parse_trace_document(collection.model_dump(mode="json")).traces[0].shot == shot
    )
    for method in trace_methods[:-1]:
        filtered = getattr(collection, method)()
        assert filtered.traces[0].shot == shot


@pytest.mark.parametrize("shot", [-1, 2**53, 1.5, True, "7"])
@pytest.mark.parametrize("collection", [False, True])
def test_shot_validation_and_mutation(shot, collection):
    from pydantic_core import PydanticSerializationError

    model = TraceData if collection else Trace
    kwargs = {} if collection else {"schema_version": SCHEMA_VERSION}
    with pytest.raises(ValueError):
        model(shot=shot, **kwargs)
    data = model(**kwargs)
    data.shot = shot
    with pytest.raises(PydanticSerializationError):
        data.model_dump_json()
    document = (
        Traces(schema_version=SCHEMA_VERSION, traces=[data]) if collection else data
    )
    with pytest.raises(PydanticSerializationError):
        document.model_dump_json()
