# Proposed v8.0 / v8.1 bench gateway

Educational synthetic signals only. Existing v7.3 release and routes remain unchanged. No clinical data, real device drivers or equipment control.

Set distinct random environment variables VG_BENCH_READ_KEY and VG_BENCH_WRITE_KEY (at least 32 characters each); generate locally using Python secrets.token_hex(32). Never commit keys. Gateway is disabled by default. Run single-worker FastAPI on localhost, then run python tools/send_bench_gateway.py. Open /bench-gateway and enter read key. Select a device and Live or Replay. Numeric adapter is available through API. To run another sender use a different bench ID. DELETE a device to clear its history. Connection commands are logical test-adapter states, not hardware control.

API prefix /api/v1/bench-gateway. POST /devices registers; GET /devices lists; POST /devices/{id}/connection/connect or disconnect; POST /devices/{id}/numeric or /ecg ingests; GET /devices/{id}/numeric or /recording reads; GET /devices/{id}/stream returns bounded NDJSON for 30 seconds; reconnect with after=last_sequence. Browser uses one-second polling. ECG frames contain 250 samples at 250 Hz, sequence and Unix milliseconds. Last 60 frames per device are retained in RAM, lost on restart. Replay is nominal one frame per second, not exact timestamp reproduction. No persistent storage or clinical waveform interpretation. Keep private local bench network, use HTTPS for remote access, and enforce proxy request size/rate limits before exposing the service.

Run python -m unittest discover -s server/tests -v with existing requirements and httpx==0.28.1. Release only after regression checks and manual browser/device verification.
