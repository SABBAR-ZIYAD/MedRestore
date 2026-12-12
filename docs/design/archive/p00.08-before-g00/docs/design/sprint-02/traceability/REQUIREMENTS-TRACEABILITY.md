# Functional traceability
| FR | UC | BP | Service UC | API/event family | Diagram |
|---|---|---|---|---|---|
| FR-01 | UC-01 | BP-01 | ID-01 | Identity auth/profile | BPMN-01 |
| FR-02,03,05 | UC-02,03 | BP-01 | ID-02, ID-03, ID-04, ID-10 | Identity auth/profile | BPMN-01 |
| FR-04,05 | UC-04 | BP-01 | ID-05, ID-10 | Identity auth/profile | BPMN-01 |
| FR-06–09 | UC-05 | BP-02 | AS-01 | Asset upload/list | BPMN-02 |
| FR-10,11 | UC-06,07 | BP-02,04 | AS-02, AS-03 | Asset upload/list; Restoration GET; Asset preview/download | BPMN-02; BPMN-04 |
| FR-14–18,21–29,35 | UC-09,10,13 | BP-03,06 | RS-01, RS-02, RS-05, RS-08, RS-09, RS-10, AS-08, AS-09, AS-11, AS-12, AS-10, IN-01, IN-02, IN-03, IN-04, IN-05 | Restoration submit/models; requested/started/succeeded/failed; Asset DELETE; completed/failed/deleted/expired | BPMN-03; BPMN-06 |
| FR-19 | UC-11 | BP-04 | RS-03 | Restoration GET; Asset preview/download | BPMN-04 |
| FR-20,29 | UC-12 | BP-05,06 | RS-04, RS-11, RS-09, RS-10, AS-08, AS-09, AS-10, AS-11, AS-12, IN-01, IN-04, IN-05, IN-06 | Restoration retry; requested/failed; Asset DELETE; completed/failed/deleted/expired | BPMN-05; BPMN-06 |
| FR-30–32 | UC-14,15,16 | BP-04 | AS-03, AS-05, AS-06 | Restoration GET; Asset preview/download | BPMN-04 |
| FR-33,34 | UC-17,18 | BP-04,06 | RS-06, RS-07 | Restoration GET; Asset preview/download; Asset DELETE; completed/failed/deleted/expired | BPMN-04; BPMN-06 |
| FR-12,13,36 | UC-08,19 | BP-06 | AS-04, AS-07, AS-10, RS-12 | Asset DELETE; completed/failed/deleted/expired | BPMN-06 |
| FR-37 | UC-20 | BP-07 | ID-06, ID-10 | Identity admin | BPMN-07 |
| FR-38 | UC-21 | BP-07 | ID-07, ID-10 | Identity admin | BPMN-07 |
| FR-39,40 | UC-22,23 | BP-07 | ID-08, ID-09, ID-10 | Identity admin | BPMN-07 |

NFR mapping: 01–06 security/upload → Identity/Asset APIs; 07/12 retention → Asset scheduler and terminal events; 08–11 performance/upload → REST and inference (unbenchmarked); 13–19 reliability/ownership/deployment → communication, outbox and DB diagrams; 20–22 observability → health/logs/trace context; 23–26 OpenAPI/tests/containers/model traceability → implementation backlog and model catalogue. This is grouped design traceability, not test coverage.
