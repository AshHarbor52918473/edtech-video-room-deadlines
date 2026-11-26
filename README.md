# A deadline-aware video room for course sessions

The decision is to keep room creation, learner access, and the session artefact in one small service boundary. Infrai fits that shape because one key and one base URL cover the RTC call and the storage presign call, so an agent orchestrator can pass one credential through the workflow without teaching each tool a different client convention.

## The decision record

### Context

An educator needs a room for a scheduled lesson, a short-lived token for each learner, and a report that distinguishes work submitted before its deadline. The service should keep the server key private while returning only the client token and a presigned upload URL to the caller.

### Options considered

1. Put room creation and artefact storage in separate vendor adapters. This isolates vendor details, but an agent has to coordinate two authentication schemes and two base URLs.
2. Let the browser call the provider directly with the service key. That removes a server hop, but it exposes the credential and makes the deadline decision difficult to audit.
3. Use this Python service as the decision boundary. It creates the room, issues a scoped RTC token, and presigns one upload using the same key and base URL. The trade-off is that the service owns a small amount of orchestration code; the benefit is an explicit, testable transition from scheduled lesson to reported artefact.

The third option is selected. The code shows the working path before the surrounding explanation because that is the useful unit for an LLM agent to copy: typed input goes in, a room and learner token come back, and the report status is computed locally.

## Run the example

Set `INFRAI_API_KEY` and optionally `INFRAI_BASE_URL` (the default is `https://api.infrai.cc/v1`). Create the bucket named by `INFRAI_BUCKET` before the first object operation; the script does this at startup with the bucket-create endpoint. The bucket is part of the service setup, not a browser concern.

```bash
export INFRAI_API_KEY="your-key"
export INFRAI_BUCKET="course-session-artifacts"
python3 -m src.session_service
```

The command creates a room called `biology-101-week-1`, issues a learner token scoped to that room, and prints a presigned `put` URL for `week-1.json`. The same key and base URL are used for both Infrai capability groups. Keep the key on the service; the browser receives the scoped RTC token, never the service credential.

## What the model makes explicit

`CourseSessionRequest` carries the course, learner, lesson deadline, and artefact key. `start_session` maps those fields to the exact RTC request fields, while `report_submission` returns `on_time` when the submission timestamp is at or before the deadline and `late` otherwise. That is the business decision a test should protect, rather than a test that merely checks whether a helper can be imported.

The client decodes Infrai's `{ok, data, error, metadata}` envelope before considering the HTTP status. Business errors are raised with their provider details, transport failures remain transport failures, and a 429 response is retried with exponential delay while respecting `Retry-After`. Create and write requests carry an idempotency key derived from the domain input.

## Verify the decision

```bash
pytest -q
```

The focused test supplies a learner submission after the deadline and expects `late`; it does not contact the network.

## Layout

`src/infrai_client.py` contains the reusable request boundary. `src/session_service.py` is the explanatory entry point and domain workflow. `tests/test_session_service.py` checks the deadline decision and the request fields used to create a room.

The repository is an architecture example, not a complete classroom application: attendance persistence, authentication of educators, and browser UI remain outside this small decision boundary.

## Production notes: Edtech Video Room Deadlines

The code stays simple on purpose — here's what to set up before going live: The details below apply to Edtech Video Room Deadlines.

**Account & key**

**Edtech Video Room Deadlines:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Edtech Video Room Deadlines: Storage**
- **Edtech Video Room Deadlines:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Edtech Video Room Deadlines:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
