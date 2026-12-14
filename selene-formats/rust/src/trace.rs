//! Rust bindings for the versioned Selene trace protocol.

use std::collections::BTreeMap;

use base64::{Engine as _, engine::general_purpose::URL_SAFE};
use serde::{Deserialize, Deserializer, Serialize, Serializer};
use serde_json::Value;

/// The only protocol version represented by this crate release.
pub const SCHEMA_VERSION: &str = "0.2.0";

/// The largest integer represented exactly by a JavaScript number.
pub const MAX_SAFE_INTEGER: u64 = (1 << 53) - 1;

/// The version of a Selene trace document.
#[derive(Clone, Copy, Debug, Default, Deserialize, PartialEq, Eq, Serialize)]
pub enum SchemaVersion {
    /// Measurements carry identities and types; future reads carry outcomes.
    #[default]
    #[serde(rename = "0.2.0")]
    V0_2_0,
}

/// A complete trace document.
#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Trace {
    pub schema_version: SchemaVersion,
    #[serde(default)]
    pub events: Vec<EventRecord>,
    #[serde(
        default,
        skip_serializing_if = "Option::is_none",
        with = "optional_json_safe_u64"
    )]
    pub shot: Option<u64>,
}

fn is_custom_event(record: &EventRecord) -> bool {
    matches!(record.event, Event::Custom { .. })
}

fn is_opaque_custom_event(record: &EventRecord) -> bool {
    matches!(
        record.event,
        Event::Custom {
            payload: CustomPayload::OpaquePayload { .. }
        }
    )
}

fn filter_events(events: &[EventRecord], predicate: fn(&EventRecord) -> bool) -> Vec<EventRecord> {
    events
        .iter()
        .filter(|record| predicate(record))
        .cloned()
        .collect()
}

impl Trace {
    fn filter(&self, predicate: fn(&EventRecord) -> bool) -> Self {
        Self {
            schema_version: self.schema_version,
            shot: self.shot,
            events: filter_events(&self.events, predicate),
        }
    }

    /// Return a trace without custom events, preserving the remaining event order.
    pub fn strip_custom_events(&self) -> Self {
        self.filter(|record| !is_custom_event(record))
    }

    /// Return a trace without opaque custom events, retaining structured metadata.
    pub fn strip_opaque_custom_events(&self) -> Self {
        self.filter(|record| !is_opaque_custom_event(record))
    }
}

/// The unversioned contents of one emulation trace.
#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
#[serde(deny_unknown_fields)]
pub struct TraceData {
    #[serde(default)]
    pub events: Vec<EventRecord>,
    #[serde(
        default,
        skip_serializing_if = "Option::is_none",
        with = "optional_json_safe_u64"
    )]
    pub shot: Option<u64>,
}

/// A versioned collection of trace data.
#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Traces {
    pub schema_version: SchemaVersion,
    pub traces: Vec<TraceData>,
}

impl Traces {
    fn filter(&self, predicate: fn(&EventRecord) -> bool) -> Self {
        Self {
            schema_version: self.schema_version,
            traces: self
                .traces
                .iter()
                .map(|trace| TraceData {
                    shot: trace.shot,
                    events: filter_events(&trace.events, predicate),
                })
                .collect(),
        }
    }

    /// Return a collection without custom events, preserving trace and event order.
    pub fn strip_custom_events(&self) -> Self {
        self.filter(|record| !is_custom_event(record))
    }

    /// Return a collection without opaque custom events, retaining structured metadata.
    pub fn strip_opaque_custom_events(&self) -> Self {
        self.filter(|record| !is_opaque_custom_event(record))
    }
}

/// Either top-level document shape accepted by the trace protocol schema.
#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
#[serde(untagged)]
pub enum TraceDocument {
    Trace(Trace),
    Traces(Traces),
}

impl TraceDocument {
    /// Return the document without custom events, preserving its top-level shape.
    pub fn strip_custom_events(&self) -> Self {
        match self {
            Self::Trace(trace) => Self::Trace(trace.strip_custom_events()),
            Self::Traces(traces) => Self::Traces(traces.strip_custom_events()),
        }
    }

    /// Return the document without opaque custom events, preserving structured metadata.
    pub fn strip_opaque_custom_events(&self) -> Self {
        match self {
            Self::Trace(trace) => Self::Trace(trace.strip_opaque_custom_events()),
            Self::Traces(traces) => Self::Traces(traces.strip_opaque_custom_events()),
        }
    }
}

/// One observed event and the stage that produced it.
#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
pub struct EventRecord {
    pub source: Source,
    pub event: Event,
}

/// A stage that produced an event.
#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
#[serde(tag = "kind")]
pub enum Source {
    UserProgram {
        #[serde(with = "json_safe_u64")]
        index: u64,
    },
    Runtime {
        #[serde(with = "json_safe_u64")]
        start_time: u64,
        #[serde(with = "json_safe_u64")]
        end_time: u64,
    },
    ErrorModel {
        #[serde(with = "json_safe_u64")]
        index: u64,
    },
    Simulator {
        #[serde(with = "json_safe_u64")]
        index: u64,
        #[serde(with = "json_safe_u64")]
        duration_ns: u64,
    },
}

/// The measurement operation requested by the runtime.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub enum MeasurementType {
    #[default]
    Standard,
    Leaked,
    Other(String),
}

impl MeasurementType {
    pub fn as_str(&self) -> &str {
        match self {
            Self::Standard => "Standard",
            Self::Leaked => "Leaked",
            Self::Other(value) => value,
        }
    }
}
impl Serialize for MeasurementType {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        if self.as_str().is_empty() {
            return Err(serde::ser::Error::custom(
                "Measurement type must be non-empty",
            ));
        }
        serializer.serialize_str(self.as_str())
    }
}
impl<'de> Deserialize<'de> for MeasurementType {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let value = String::deserialize(deserializer)?;
        match value.as_str() {
            "" => Err(serde::de::Error::custom(
                "Measurement type must be non-empty",
            )),
            "Standard" => Ok(Self::Standard),
            "Leaked" => Ok(Self::Leaked),
            _ => Ok(Self::Other(value)),
        }
    }
}

/// A runtime future result with string, numeric, boolean, null, array, or object values.
#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[serde(untagged)]
pub enum FutureResultValue {
    String(String),
    Number(#[serde(with = "safe_numbers")] serde_json::Number),
    Boolean(bool),
    Array(Vec<FutureResultValue>),
    Object(BTreeMap<String, FutureResultValue>),
    #[default]
    Null,
}

impl FutureResultValue {
    pub fn as_u64(&self) -> Option<u64> {
        match self {
            Self::Number(value) => value.as_u64(),
            _ => None,
        }
    }
}
impl From<u64> for FutureResultValue {
    fn from(value: u64) -> Self {
        Self::Number(value.into())
    }
}
impl TryFrom<Value> for FutureResultValue {
    type Error = serde_json::Error;
    fn try_from(value: Value) -> Result<Self, Self::Error> {
        serde_json::from_value(value)
    }
}

/// An event in the Selene trace protocol.
#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
#[serde(tag = "kind")]
pub enum Event {
    Gate {
        #[serde(default)]
        #[serde(with = "json_safe_u64s")]
        qubits: Vec<u64>,
        gate_name: String,
        #[serde(default)]
        params: Vec<GateParameter>,
        #[serde(default)]
        predicates: Vec<PredicateResult>,
    },
    Measurement {
        #[serde(with = "json_safe_u64")]
        qubit: u64,
        #[serde(default)]
        measurement_type: MeasurementType,
        #[serde(default, with = "optional_json_safe_u64")]
        result_id: Option<u64>,
    },
    FutureRead {
        #[serde(with = "json_safe_u64")]
        result_id: u64,
    },
    FutureResult {
        #[serde(with = "json_safe_u64")]
        result_id: u64,
        outcome: FutureResultValue,
    },
    Reset {
        #[serde(with = "json_safe_u64")]
        qubit: u64,
    },
    Custom {
        payload: CustomPayload,
    },
}

mod optional_json_safe_u64 {
    use super::*;
    pub fn serialize<S: Serializer>(value: &Option<u64>, serializer: S) -> Result<S::Ok, S::Error> {
        match value {
            Some(value) => json_safe_u64::serialize(value, serializer),
            None => serializer.serialize_none(),
        }
    }
    pub fn deserialize<'de, D: Deserializer<'de>>(
        deserializer: D,
    ) -> Result<Option<u64>, D::Error> {
        let value = Option::<u64>::deserialize(deserializer)?;
        if value.is_some_and(|value| value > MAX_SAFE_INTEGER) {
            return Err(serde::de::Error::custom(
                "integer exceeds JavaScript's safe range",
            ));
        }
        Ok(value)
    }
}

/// A predicate associated with a gate event.
#[derive(Clone, Debug, Deserialize, PartialEq, Eq, Serialize)]
pub struct PredicateResult {
    pub predicate: String,
    pub result: bool,
}

/// A gate parameter.
#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
#[serde(untagged)]
pub enum GateParameter {
    Boolean(bool),
    Integer(#[serde(with = "safe_numbers")] i64),
    Float(#[serde(with = "safe_numbers")] f64),
}

/// A custom event payload.
#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
#[serde(tag = "kind")]
pub enum CustomPayload {
    OpaquePayload {
        #[serde(with = "u64_hex_string")]
        tag: u64,
        #[serde(with = "base64_bytes")]
        data: Vec<u8>,
    },
    KeyValuePairPayload {
        data: BTreeMap<String, KeyValue>,
    },
}

/// A value accepted by `KeyValuePairPayload.data`.
#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
#[serde(untagged)]
pub enum KeyValue {
    String(String),
    Integer(#[serde(with = "safe_numbers")] i64),
    Float(#[serde(with = "safe_numbers")] f64),
    Boolean(bool),
    Integers(#[serde(with = "safe_numbers")] Vec<i64>),
    Floats(#[serde(with = "safe_numbers")] Vec<f64>),
    Strings(Vec<String>),
    Booleans(Vec<bool>),
}

mod safe_numbers {
    use super::*;

    pub trait Valid {
        fn is_valid(&self) -> bool;
    }

    impl Valid for i64 {
        fn is_valid(&self) -> bool {
            self.unsigned_abs() <= MAX_SAFE_INTEGER
        }
    }

    impl Valid for f64 {
        fn is_valid(&self) -> bool {
            self.is_finite() && (self.fract() != 0.0 || self.abs() <= MAX_SAFE_INTEGER as f64)
        }
    }

    impl Valid for serde_json::Number {
        fn is_valid(&self) -> bool {
            self.as_f64().is_some_and(|value| value.is_valid())
        }
    }

    impl<T: Valid> Valid for Vec<T> {
        fn is_valid(&self) -> bool {
            self.iter().all(Valid::is_valid)
        }
    }

    pub fn serialize<T: Valid + Serialize, S: Serializer>(
        value: &T,
        serializer: S,
    ) -> Result<S::Ok, S::Error> {
        if !value.is_valid() {
            return Err(serde::ser::Error::custom(
                "invalid or unsafe integer-valued number",
            ));
        }
        value.serialize(serializer)
    }

    pub fn deserialize<'de, T: Valid + Deserialize<'de>, D: Deserializer<'de>>(
        deserializer: D,
    ) -> Result<T, D::Error> {
        let value = T::deserialize(deserializer)?;
        if !value.is_valid() {
            return Err(serde::de::Error::custom(
                "invalid or unsafe integer-valued number",
            ));
        }
        Ok(value)
    }
}

mod base64_bytes {
    use super::*;
    use base64::engine::general_purpose::URL_SAFE_NO_PAD;

    pub fn serialize<S>(value: &[u8], serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        serializer.serialize_str(&URL_SAFE.encode(value))
    }

    pub fn deserialize<'de, D>(deserializer: D) -> Result<Vec<u8>, D::Error>
    where
        D: Deserializer<'de>,
    {
        let encoded = String::deserialize(deserializer)?;
        // Accept omitted padding, but keep explicitly padded input strict.
        let engine = if encoded.contains('=') {
            &URL_SAFE
        } else {
            &URL_SAFE_NO_PAD
        };
        engine.decode(encoded).map_err(serde::de::Error::custom)
    }
}

mod u64_hex_string {
    use super::*;

    pub fn serialize<S>(value: &u64, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        serializer.serialize_str(&format!("0x{value:X}"))
    }

    pub fn deserialize<'de, D>(deserializer: D) -> Result<u64, D::Error>
    where
        D: Deserializer<'de>,
    {
        let value = String::deserialize(deserializer)?;
        parse(&value).map_err(serde::de::Error::custom)
    }

    pub(super) fn parse(value: &str) -> Result<u64, &'static str> {
        let digits = value
            .strip_prefix("0x")
            .ok_or("expected a canonical unsigned hexadecimal string")?;
        (!digits.is_empty()
            && digits.len() <= 16
            && (digits == "0" || !digits.starts_with('0'))
            && digits
                .bytes()
                .all(|byte| byte.is_ascii_digit() || (b'A'..=b'F').contains(&byte)))
        .then_some(())
        .ok_or("expected a canonical unsigned hexadecimal string")?;

        u64::from_str_radix(digits, 16).map_err(|_| "expected an unsigned 64-bit integer")
    }
}

mod json_safe_u64 {
    use super::*;

    pub fn serialize<S>(value: &u64, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        if *value > MAX_SAFE_INTEGER {
            return Err(serde::ser::Error::custom(
                "integer exceeds JavaScript's safe integer range",
            ));
        }
        serializer.serialize_u64(*value)
    }

    pub fn deserialize<'de, D>(deserializer: D) -> Result<u64, D::Error>
    where
        D: Deserializer<'de>,
    {
        let value = u64::deserialize(deserializer)?;
        (value <= MAX_SAFE_INTEGER)
            .then_some(value)
            .ok_or_else(|| serde::de::Error::custom("integer exceeds JavaScript's safe range"))
    }
}

mod json_safe_u64s {
    use super::*;

    pub fn serialize<S>(values: &[u64], serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        if values.iter().any(|value| *value > MAX_SAFE_INTEGER) {
            return Err(serde::ser::Error::custom(
                "integer exceeds JavaScript's safe integer range",
            ));
        }
        values.serialize(serializer)
    }

    pub fn deserialize<'de, D>(deserializer: D) -> Result<Vec<u64>, D::Error>
    where
        D: Deserializer<'de>,
    {
        let values = Vec::<u64>::deserialize(deserializer)?;
        values
            .iter()
            .all(|value| *value <= MAX_SAFE_INTEGER)
            .then_some(values)
            .ok_or_else(|| serde::de::Error::custom("integer exceeds JavaScript's safe range"))
    }
}

/// Parse a current or versionless legacy trace JSON document.
pub fn parse_trace_json(input: &str) -> Result<Trace, serde_json::Error> {
    parse_trace_value(serde_json::from_str(input)?)
}

/// Parse a current or versionless legacy trace JSON value.
pub fn parse_trace_value(mut value: Value) -> Result<Trace, serde_json::Error> {
    let is_legacy = value
        .as_object()
        .is_some_and(|document| !document.contains_key("schema_version"));
    if is_legacy {
        upgrade_legacy_value(&mut value)?;
    }
    upgrade_version(&mut value)?;
    serde_json::from_value(value)
}

/// Parse a current trace or trace collection, or a versionless legacy trace.
pub fn parse_trace_document_json(input: &str) -> Result<TraceDocument, serde_json::Error> {
    parse_trace_document_value(serde_json::from_str(input)?)
}

/// Parse a current trace-document value or a versionless legacy trace value.
pub fn parse_trace_document_value(mut value: Value) -> Result<TraceDocument, serde_json::Error> {
    let is_legacy = value
        .as_object()
        .is_some_and(|document| !document.contains_key("schema_version"));
    if is_legacy {
        return parse_trace_value(value).map(TraceDocument::Trace);
    }
    upgrade_version(&mut value)?;
    serde_json::from_value(value)
}

fn check_previous_events(value: &Value) -> Result<(), serde_json::Error> {
    if let Some(events) = value.get("events").and_then(Value::as_array)
        && events.iter().any(|record| {
            record
                .get("event")
                .and_then(|event| event.get("kind"))
                .and_then(Value::as_str)
                .is_some_and(|kind| matches!(kind, "FutureRead" | "FutureResult"))
        })
    {
        return Err(<serde_json::Error as serde::de::Error>::custom(
            "FutureRead and FutureResult require trace schema 0.2.0",
        ));
    }
    if let Some(traces) = value.get("traces").and_then(Value::as_array) {
        for trace in traces {
            check_previous_events(trace)?;
        }
    }
    Ok(())
}

fn upgrade_version(value: &mut Value) -> Result<(), serde_json::Error> {
    if value.get("schema_version").and_then(Value::as_str) == Some("0.1.0") {
        check_previous_events(value)?;
        value["schema_version"] = SCHEMA_VERSION.into();
    }
    Ok(())
}

fn upgrade_legacy_value(value: &mut Value) -> Result<(), serde_json::Error> {
    check_previous_events(value)?;
    let document = value.as_object_mut().ok_or_else(|| {
        <serde_json::Error as serde::de::Error>::custom("trace document must be a JSON object")
    })?;
    if document.contains_key("traces") {
        return Err(<serde_json::Error as serde::de::Error>::custom(
            "versionless trace collections are not supported",
        ));
    }
    document.insert(
        "schema_version".to_owned(),
        Value::String(SCHEMA_VERSION.to_owned()),
    );

    if let Some(events) = document.get_mut("events").and_then(Value::as_array_mut) {
        for record in events {
            let Some(payload) = record
                .get_mut("event")
                .and_then(Value::as_object_mut)
                .filter(|event| event.get("kind").and_then(Value::as_str) == Some("Custom"))
                .and_then(|event| event.get_mut("payload"))
                .and_then(Value::as_object_mut)
                .filter(|payload| {
                    payload.get("kind").and_then(Value::as_str) == Some("OpaquePayload")
                })
            else {
                continue;
            };

            let tag = payload.get("tag").and_then(Value::as_u64).ok_or_else(|| {
                <serde_json::Error as serde::de::Error>::custom(
                    "legacy OpaquePayload.tag must be an unsigned JSON integer",
                )
            })?;
            payload.insert("tag".to_owned(), Value::String(format!("0x{tag:X}")));
            // Accept either legacy alphabet; the normal decoder still validates
            // padding and contents, and serialization always uses base64url.
            if let Some(Value::String(data)) = payload.get_mut("data") {
                *data = data.replace('+', "-").replace('/', "_");
            }
        }
    }

    document.retain(|key, _| matches!(key.as_str(), "schema_version" | "events"));

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn filter_test_events() -> [EventRecord; 4] {
        serde_json::from_value(serde_json::json!([
            {"source": {"kind": "UserProgram", "index": 0}, "event": {"kind": "Gate", "gate_name": "H", "qubits": [0]}},
            {"source": {"kind": "UserProgram", "index": 1}, "event": {"kind": "Custom", "payload": {"kind": "OpaquePayload", "tag": "0x1", "data": ""}}},
            {"source": {"kind": "UserProgram", "index": 2}, "event": {"kind": "Custom", "payload": {"kind": "KeyValuePairPayload", "data": {"name": "test"}}}},
            {"source": {"kind": "Runtime", "start_time": 5, "end_time": 5}, "event": {"kind": "FutureResult", "result_id": 42, "outcome": 1}}
        ]))
        .unwrap()
    }

    #[test]
    fn custom_event_filters_preserve_other_events_and_the_original() {
        let [gate, opaque, kv, result] = filter_test_events();
        let trace = Trace {
            schema_version: SchemaVersion::V0_2_0,
            events: vec![gate.clone(), opaque, kv.clone(), result.clone()],
            shot: Some(7),
        };
        let original = trace.clone();
        assert_eq!(
            trace.strip_custom_events(),
            Trace {
                schema_version: SchemaVersion::V0_2_0,
                events: vec![gate.clone(), result.clone()],
                shot: Some(7),
            }
        );
        assert_eq!(
            trace.strip_opaque_custom_events(),
            Trace {
                schema_version: SchemaVersion::V0_2_0,
                events: vec![gate, kv, result],
                shot: Some(7),
            }
        );
        assert_eq!(trace, original);
    }

    #[test]
    fn collection_custom_event_filters_preserve_traces_and_the_original() {
        let [gate, opaque, kv, result] = filter_test_events();
        let traces = Traces {
            schema_version: SchemaVersion::V0_2_0,
            traces: vec![
                TraceData {
                    events: vec![gate.clone(), opaque, kv.clone(), result.clone()],
                    shot: Some(7),
                },
                TraceData {
                    events: vec![],
                    shot: None,
                },
            ],
        };
        let original = traces.clone();
        assert_eq!(
            traces.strip_custom_events(),
            Traces {
                schema_version: SchemaVersion::V0_2_0,
                traces: vec![
                    TraceData {
                        events: vec![gate.clone(), result.clone()],
                        shot: Some(7),
                    },
                    TraceData {
                        events: vec![],
                        shot: None,
                    },
                ],
            }
        );
        assert_eq!(
            traces.strip_opaque_custom_events(),
            Traces {
                schema_version: SchemaVersion::V0_2_0,
                traces: vec![
                    TraceData {
                        events: vec![gate, kv, result],
                        shot: Some(7),
                    },
                    TraceData {
                        events: vec![],
                        shot: None,
                    },
                ],
            }
        );
        assert_eq!(traces, original);
    }

    #[test]
    fn trace_document_filters_preserve_each_document_shape() {
        let [gate, opaque, kv, result] = filter_test_events();
        let trace = Trace {
            schema_version: SchemaVersion::V0_2_0,
            events: vec![gate, opaque, kv, result],
            shot: None,
        };
        let traces = Traces {
            schema_version: SchemaVersion::V0_2_0,
            traces: vec![TraceData {
                events: trace.events.clone(),
                shot: Some(7),
            }],
        };

        assert_eq!(
            TraceDocument::Trace(trace.clone()).strip_custom_events(),
            TraceDocument::Trace(trace.strip_custom_events())
        );
        assert_eq!(
            TraceDocument::Trace(trace.clone()).strip_opaque_custom_events(),
            TraceDocument::Trace(trace.strip_opaque_custom_events())
        );
        assert_eq!(
            TraceDocument::Traces(traces.clone()).strip_custom_events(),
            TraceDocument::Traces(traces.strip_custom_events())
        );
        assert_eq!(
            TraceDocument::Traces(traces.clone()).strip_opaque_custom_events(),
            TraceDocument::Traces(traces.strip_opaque_custom_events())
        );
    }

    #[test]
    fn string_future_result_values_round_trip_recursively() {
        for outcome in [
            serde_json::json!("0"),
            serde_json::json!("text"),
            serde_json::json!(["text"]),
            serde_json::json!({"value": [1, {"nested": "text"}]}),
        ] {
            let value = FutureResultValue::try_from(outcome.clone()).unwrap();
            assert_eq!(serde_json::to_value(value).unwrap(), outcome);
            let record =
                serde_json::json!({"kind": "FutureResult", "result_id": 42, "outcome": outcome});
            let event: Event = serde_json::from_value(record.clone()).unwrap();
            assert_eq!(serde_json::to_value(event).unwrap(), record);
        }
    }

    #[test]
    fn extension_measurements_and_results_preserve_json_values() {
        for outcome in [
            serde_json::json!(null),
            serde_json::json!(true),
            serde_json::json!(-3),
            serde_json::json!(0.25),
            serde_json::json!([1, null, {"value": false}]),
            serde_json::json!({"kind": 1, "tag": 42, "data": [true, null]}),
        ] {
            let value =
                serde_json::json!({"kind": "FutureResult", "result_id": 42, "outcome": outcome});
            let event: Event = serde_json::from_value(value.clone()).unwrap();
            assert_eq!(serde_json::to_value(event).unwrap(), value);
        }
        let value = serde_json::json!({"kind": "Measurement", "qubit": 3, "result_id": 42, "measurement_type": "com.example/Custom"});
        let event: Event = serde_json::from_value(value.clone()).unwrap();
        assert_eq!(serde_json::to_value(event).unwrap(), value);
        for measurement_type in [
            serde_json::json!(""),
            serde_json::json!(null),
            serde_json::json!(1),
            serde_json::json!(true),
        ] {
            assert!(serde_json::from_value::<Event>(serde_json::json!({"kind": "Measurement", "qubit": 0, "measurement_type": measurement_type})).is_err());
        }
        assert!(serde_json::to_value(MeasurementType::Other(String::new())).is_err());
        assert!(
            serde_json::from_value::<Event>(
                serde_json::json!({"kind": "FutureResult", "result_id": 42})
            )
            .is_err()
        );
        for value in [
            serde_json::json!({"nested": [MAX_SAFE_INTEGER + 1]}),
            serde_json::json!({"nested": [-((MAX_SAFE_INTEGER + 1) as i64)]}),
        ] {
            assert!(FutureResultValue::try_from(value.clone()).is_err());
            assert!(
                serde_json::from_value::<Event>(
                    serde_json::json!({"kind": "FutureResult", "result_id": 42, "outcome": value})
                )
                .is_err()
            );
        }
    }

    #[test]
    fn future_reads_preserve_result_identity() {
        let event = Event::FutureRead { result_id: 42 };
        let value = serde_json::json!({"kind": "FutureRead", "result_id": 42});
        assert_eq!(serde_json::to_value(&event).unwrap(), value);
        assert_eq!(serde_json::from_value::<Event>(value).unwrap(), event);
        for result_id in [
            serde_json::json!(-1),
            serde_json::json!(true),
            serde_json::json!(MAX_SAFE_INTEGER + 1),
        ] {
            assert!(
                serde_json::from_value::<Event>(
                    serde_json::json!({"kind": "FutureRead", "result_id": result_id})
                )
                .is_err()
            );
        }
    }

    #[test]
    fn future_result_requires_current_schema() {
        for version in [None, Some("0.1.0")] {
            let mut value = serde_json::json!({"events": [{"source": {"kind": "Runtime", "start_time": 0, "end_time": 0}, "event": {"kind": "FutureResult", "result_id": 42, "outcome": 0}}]});
            if let Some(version) = version {
                value["schema_version"] = version.into();
            }
            assert!(parse_trace_value(value).is_err());
        }
    }

    #[test]
    fn measurement_results_validate_and_round_trip() {
        for (outcome, valid) in [(0, true), (1, true), (2, true), (3, true)] {
            let value =
                serde_json::json!({"kind": "FutureResult", "result_id": 42, "outcome": outcome});
            let parsed = serde_json::from_value::<Event>(value.clone());
            assert_eq!(parsed.is_ok(), valid);
            if let Ok(parsed) = parsed {
                assert_eq!(serde_json::to_value(parsed).unwrap(), value);
            }
        }
        let event = Event::FutureResult {
            result_id: 42,
            outcome: FutureResultValue::Object(BTreeMap::from([(
                "invalid".into(),
                FutureResultValue::Array(vec![FutureResultValue::Number(
                    (MAX_SAFE_INTEGER + 1).into(),
                )]),
            )])),
        };
        assert!(serde_json::to_value(event).is_err());
        let trace = parse_trace_json(r#"{"schema_version":"0.1.0","events":[{"source":{"kind":"Runtime","start_time":0,"end_time":1},"event":{"kind":"Measurement","qubit":3}}]}"#).unwrap();
        assert_eq!(trace.schema_version, SchemaVersion::V0_2_0);
        assert!(matches!(
            trace.events[0].event,
            Event::Measurement {
                result_id: None,
                ..
            }
        ));
    }

    #[test]
    fn numeric_values_enforce_signed_safe_integer_bounds() {
        for (json, valid) in [
            ("9007199254740991", true),
            ("-9007199254740991", true),
            ("9007199254740992", false),
            ("-9007199254740992", false),
            ("100000000000000000000", false),
            ("1e20", false),
            ("-1e20", false),
            ("0", true),
            ("0.5", true),
            ("-1.5", true),
            ("true", true),
        ] {
            assert_eq!(
                serde_json::from_str::<GateParameter>(json).is_ok(),
                valid,
                "{json}"
            );
            assert_eq!(
                serde_json::from_str::<KeyValue>(json).is_ok(),
                valid,
                "{json}"
            );
            assert_eq!(
                serde_json::from_str::<KeyValue>(&format!("[{json}]")).is_ok(),
                valid,
                "{json}"
            );
        }
        for value in [
            GateParameter::Integer(i64::MAX),
            GateParameter::Float(1e20),
            GateParameter::Float(f64::NAN),
        ] {
            assert!(serde_json::to_string(&value).is_err());
        }
        for value in [
            KeyValue::Integer(i64::MIN),
            KeyValue::Float(-1e20),
            KeyValue::Integers(vec![i64::MAX]),
            KeyValue::Floats(vec![1e20]),
        ] {
            assert!(serde_json::to_string(&value).is_err());
        }
    }

    #[test]
    fn minimal_example_deserializes() {
        let trace: Trace = serde_json::from_str(include_str!("../tests/fixtures/minimal.json"))
            .expect("minimal example must conform to the trace model");

        assert_eq!(trace.schema_version, SchemaVersion::V0_2_0);
        assert_eq!(trace.events.len(), 1);
    }

    #[test]
    fn preserves_json_precision() {
        let trace = parse_trace_json(include_str!("../tests/fixtures/floating-point.json"))
            .expect("floating-point fixture must deserialize");
        let json = serde_json::to_string(&trace).expect("floating-point trace must serialize");
        let (_, params) = json
            .split_once(r#""params":["#)
            .expect("serialized gate must include parameters");
        let (parameter, _) = params.split_once(']').expect("parameters must be an array");
        assert_eq!(parameter, "1.2082818773949187");
    }

    #[test]
    fn all_event_types_example_deserializes() {
        let trace: Trace =
            serde_json::from_str(include_str!("../tests/fixtures/all-event-types.json"))
                .expect("all event types example must conform to the trace model");

        assert_eq!(trace.events.len(), 5);
    }

    #[test]
    fn traces_example_deserializes_as_a_collection_document() {
        let document: TraceDocument =
            serde_json::from_str(include_str!("../tests/fixtures/traces.json"))
                .expect("traces example must conform to the trace model");

        let TraceDocument::Traces(traces) = document else {
            panic!("traces example must deserialize as Traces");
        };
        assert_eq!(traces.schema_version, SchemaVersion::V0_2_0);
        assert_eq!(traces.traces.len(), 2);
    }

    #[test]
    fn trace_document_parser_accepts_singular_and_collection_documents() {
        assert!(matches!(
            parse_trace_document_json(include_str!("../tests/fixtures/minimal.json")),
            Ok(TraceDocument::Trace(_))
        ));
        assert!(matches!(
            parse_trace_document_json(include_str!("../tests/fixtures/traces.json")),
            Ok(TraceDocument::Traces(_))
        ));
    }

    #[test]
    fn trace_document_parser_rejects_a_versionless_collection() {
        assert!(parse_trace_document_json(r#"{"traces":[]}"#).is_err());
    }

    #[test]
    fn unsupported_schema_version_is_rejected() {
        let result = serde_json::from_str::<Trace>(r#"{"schema_version":"1.0.0"}"#);

        assert!(result.is_err());
    }

    #[test]
    fn unsigned_trace_values_reject_negative_integers() {
        for source in [
            r#"{"kind":"UserProgram","index":-1}"#,
            r#"{"kind":"Runtime","start_time":-1,"end_time":0}"#,
            r#"{"kind":"Runtime","start_time":0,"end_time":-1}"#,
            r#"{"kind":"ErrorModel","index":-1}"#,
            r#"{"kind":"Simulator","index":-1,"duration_ns":0}"#,
            r#"{"kind":"Simulator","index":0,"duration_ns":-1}"#,
        ] {
            assert!(serde_json::from_str::<Source>(source).is_err());
        }

        for event in [
            r#"{"kind":"Gate","gate_name":"H","qubits":[-1]}"#,
            r#"{"kind":"Measurement","qubit":-1}"#,
            r#"{"kind":"Reset","qubit":-1}"#,
            r#"{"kind":"Custom","payload":{"kind":"OpaquePayload","tag":"-1","data":"dHJhY2U="}}"#,
        ] {
            assert!(serde_json::from_str::<Event>(event).is_err());
        }
    }

    #[test]
    fn safe_integer_fields_enforce_the_javascript_range() {
        let valid = format!(r#"{{"kind":"UserProgram","index":{MAX_SAFE_INTEGER}}}"#);
        assert!(serde_json::from_str::<Source>(&valid).is_ok());

        let invalid = format!(
            r#"{{"kind":"UserProgram","index":{}}}"#,
            MAX_SAFE_INTEGER + 1
        );
        assert!(serde_json::from_str::<Source>(&invalid).is_err());
        assert!(
            serde_json::to_string(&Source::UserProgram {
                index: MAX_SAFE_INTEGER + 1,
            })
            .is_err()
        );
    }

    #[test]
    fn opaque_payload_uses_base64url_in_json() {
        let payload = CustomPayload::OpaquePayload {
            tag: 1,
            data: b"trace".to_vec(),
        };

        assert_eq!(
            serde_json::to_string(&payload).expect("payload must serialize"),
            r#"{"kind":"OpaquePayload","tag":"0x1","data":"dHJhY2U="}"#,
        );
    }

    #[test]
    fn opaque_payload_accepts_optional_base64url_padding() {
        for (encoded, decoded, canonical) in [
            ("Zg", &b"f"[..], "Zg=="),
            ("Zg==", &b"f"[..], "Zg=="),
            ("Zm8", &b"fo"[..], "Zm8="),
            ("Zm8=", &b"fo"[..], "Zm8="),
            ("-_8", &[0xfb, 0xff][..], "-_8="),
        ] {
            let input = serde_json::json!({
                "kind": "OpaquePayload", "tag": "0x1", "data": encoded
            });
            let payload: CustomPayload = serde_json::from_value(input).unwrap();
            assert_eq!(
                payload,
                CustomPayload::OpaquePayload {
                    tag: 1,
                    data: decoded.to_vec()
                },
                "{encoded}"
            );
            let output = serde_json::to_value(&payload).unwrap();
            assert_eq!(output["data"], canonical);
            assert_eq!(
                serde_json::from_value::<CustomPayload>(output).unwrap(),
                payload
            );
        }
    }

    #[test]
    fn opaque_payload_rejects_invalid_base64url() {
        for encoded in ["Z", "Zg=", "Zg===", "Zm8==", "+/8=", "+/8", "Zg==\n"] {
            let input = serde_json::json!({
                "kind": "OpaquePayload", "tag": "0x1", "data": encoded
            });
            assert!(
                serde_json::from_value::<CustomPayload>(input).is_err(),
                "{encoded:?}"
            );
        }
    }

    #[test]
    fn opaque_payload_rejects_nonzero_pad_bits_in_current_and_legacy_traces() {
        for encoded in ["Zh", "Zh==", "Zm9", "Zm9=", "-_9", "-_9=", "+/9", "+/9="] {
            for legacy in [false, true] {
                let mut document = serde_json::json!({
                    "events": [{
                        "source": {"kind": "UserProgram", "index": 0},
                        "event": {
                            "kind": "Custom",
                            "payload": {"kind": "OpaquePayload", "tag": 1, "data": encoded}
                        }
                    }]
                });
                if !legacy {
                    document["schema_version"] = Value::String("0.2.0".into());
                    document["events"][0]["event"]["payload"]["tag"] = Value::String("0x1".into());
                }
                assert!(
                    parse_trace_value(document).is_err(),
                    "{encoded}, legacy={legacy}"
                );
            }
        }
    }

    #[test]
    fn opaque_payload_tag_requires_a_canonical_uint64_hexadecimal_string() {
        for tag in [
            "0x0",
            "0x1",
            "0x11A12517",
            "0xFFFFFFFFFFFFFFFF",
            "0x10000000000000000",
            "-1",
            "01",
            "1",
            "0x01",
            "0xabcdef",
            "0X1",
            "0x",
            "0x1\n",
            " 0x1",
            "0xG",
        ] {
            let document = format!(r#"{{"kind":"OpaquePayload","tag":{tag:?},"data":"dHJhY2U="}}"#);
            let result = serde_json::from_str::<CustomPayload>(&document);
            assert_eq!(
                result.is_ok(),
                matches!(tag, "0x0" | "0x1" | "0x11A12517" | "0xFFFFFFFFFFFFFFFF")
            );
            if let Ok(payload) = result {
                assert_eq!(serde_json::to_value(payload).unwrap()["tag"], tag);
            }
        }

        let numeric_tag = serde_json::from_str::<CustomPayload>(
            r#"{"kind":"OpaquePayload","tag":1,"data":"dHJhY2U="}"#,
        );
        assert!(numeric_tag.is_err());
    }

    #[test]
    fn legacy_opaque_payload_alphabets_round_trip_as_base64url() {
        for encoded in ["+/8=", "-_8="] {
            let input = serde_json::json!({
                "events": [{
                    "source": {"kind": "UserProgram", "index": 0},
                    "event": {
                        "kind": "Custom",
                        "payload": {"kind": "OpaquePayload", "tag": 1, "data": encoded}
                    }
                }]
            });
            let trace = parse_trace_json(&input.to_string()).expect("legacy alphabet is accepted");
            let Event::Custom {
                payload: CustomPayload::OpaquePayload { tag, data },
            } = &trace.events[0].event
            else {
                panic!("expected opaque payload");
            };
            assert_eq!(*tag, 1);
            assert_eq!(data, &[0xfb, 0xff]);

            let mut output = serde_json::to_value(&trace).expect("trace serializes");
            assert_eq!(output["events"][0]["event"]["payload"]["data"], "-_8=");
            assert_eq!(output["events"][0]["event"]["payload"]["tag"], "0x1");
            assert_eq!(parse_trace_value(output.clone()).unwrap(), trace);

            output["events"][0]["event"]["payload"]["data"] = Value::String("+/8=".into());
            assert!(
                parse_trace_value(output).is_err(),
                "versioned input requires base64url"
            );
        }
    }

    #[test]
    fn versionless_legacy_trace_is_upgraded() {
        let trace = parse_trace_json(include_str!("../tests/fixtures/legacy.json"))
            .expect("legacy example must be supported");

        assert_eq!(trace.schema_version, SchemaVersion::V0_2_0);
        assert_eq!(trace.events.len(), 2);
        assert!(matches!(
            &trace.events[1].event,
            Event::Custom {
                payload: CustomPayload::OpaquePayload {
                    tag: 11616494188317837126,
                    ..
                }
            }
        ));
    }

    #[test]
    fn shot_round_trips_and_survives_filters() {
        for shot in [0, 17, MAX_SAFE_INTEGER] {
            let document =
                serde_json::json!({"schema_version": SCHEMA_VERSION, "shot": shot, "events": []});
            let trace = parse_trace_value(document.clone()).unwrap();
            assert_eq!(trace.shot, Some(shot));
            assert_eq!(serde_json::to_value(&trace).unwrap(), document);
            assert_eq!(trace.strip_custom_events().shot, Some(shot));
            assert_eq!(trace.strip_opaque_custom_events().shot, Some(shot));
            let collection = serde_json::json!({"schema_version": SCHEMA_VERSION, "traces": [{"shot": shot, "events": []}]});
            let parsed = parse_trace_document_value(collection.clone()).unwrap();
            let TraceDocument::Traces(traces) = &parsed else {
                panic!("expected a trace collection");
            };
            assert_eq!(serde_json::to_value(&parsed).unwrap(), collection);
            assert_eq!(traces.strip_custom_events().traces[0].shot, Some(shot));
            assert_eq!(
                traces.strip_opaque_custom_events().traces[0].shot,
                Some(shot)
            );
        }
        let trace =
            parse_trace_value(serde_json::json!({"schema_version": SCHEMA_VERSION})).unwrap();
        assert_eq!(trace.shot, None);
        assert!(serde_json::to_value(trace).unwrap().get("shot").is_none());
    }

    #[test]
    fn shot_rejects_invalid_values_and_mutations() {
        for shot in [
            serde_json::json!(-1),
            serde_json::json!(MAX_SAFE_INTEGER + 1),
            serde_json::json!(1.5),
            serde_json::json!(true),
            serde_json::json!("7"),
        ] {
            assert!(
                parse_trace_value(
                    serde_json::json!({"schema_version": SCHEMA_VERSION, "shot": shot})
                )
                .is_err()
            );
            assert!(parse_trace_document_value(serde_json::json!({"schema_version": SCHEMA_VERSION, "traces": [{"shot": shot}]})).is_err());
        }
        let mut trace =
            parse_trace_value(serde_json::json!({"schema_version": SCHEMA_VERSION})).unwrap();
        trace.shot = Some(MAX_SAFE_INTEGER + 1);
        assert!(serde_json::to_value(trace).is_err());
        let data = TraceData {
            events: vec![],
            shot: Some(u64::MAX),
        };
        assert!(serde_json::to_value(data).is_err());
    }
}
