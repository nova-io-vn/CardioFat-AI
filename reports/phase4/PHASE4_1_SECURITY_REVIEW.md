# Phase 4.1 security review

**Scope:** Source review and synthetic automated tests of the local development
backend and clients. This is not a security certification, penetration test,
privacy impact assessment, or approval to use real patient data.

| Check | Result | Evidence / limitation |
|---|---|---|
| API rejects a non-loopback peer | PASS | Middleware checks `request.client.host`; a synthetic remote peer with a spoofed `Host: localhost` is rejected. |
| Cross-origin writes rejected | PASS | Synthetic API test sends an external Origin and receives 403. |
| Path traversal does not reach filesystem | PASS (tested request) | Encoded traversal request did not create or expose the sentinel outside storage. API accepts IDs, never filesystem paths. |
| Server-owned path containment | PASS (code review) | Stored relative paths are resolved under the configured root before file access. |
| Upload validation | PASS | Synthetic tests cover extension rejection, malformed DICOM, file count/size bounds, and aggregate upload limit. |
| Patient identifiers absent from response/export/log | PASS (synthetic tags) | Synthetic PatientName/ID/birth-date markers are absent from import response, export manifest, and captured API logs. Real patient data was not inspected. |
| Frontend logs avoid payloads | PASS (source review) | No `console.log/error/warn` calls are present in the clients. Upload filenames are replaced with counts in the Web UI and generated names in Desktop. |
| External service calls | PASS (source review only) | Web uses a same-origin `/api/v1` fetch; Desktop restricts to HTTP loopback; backend has no external service client. The test runner made no external calls. |
| Arbitrary filesystem access | PASS (code review/tests) | Clients submit uploaded files or generated IDs, not filesystem paths; APIs omit internal storage paths. |
| Real runtime network egress | NOT_TESTED | No packet capture or OS-level egress monitor was used. Static code review found no external-service request path. |
| Authentication / authorization | NOT_IMPLEMENTED | Local single-user prototype; no login, roles, or access control. |
| Encryption at rest | NOT_IMPLEMENTED | Local SQLite, HU volumes, masks, and exports are not application-encrypted. |
| Reviewer identity in audit | NOT_IMPLEMENTED | Audit records have no authenticated actor identity. |
| Multi-user access / concurrency governance | NOT_IMPLEMENTED | Not a shared server; no multi-user permission model. |

Do not expose this backend to a LAN or use it with real patient data based on
this review. Local storage still contains sensitive derived medical images;
host access controls and applicable institutional authorization are required.
