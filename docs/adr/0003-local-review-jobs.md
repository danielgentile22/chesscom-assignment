# Run one review at a time in a single FastAPI worker

The app serves one local reviewer. A FastAPI background task runs the pipeline
while the browser polls the job once per second. Only the Stockfish stage
reports a measured percentage. Coaching and verification show their stage name.

The worker retains the last 16 username lookups so the selected game can go
straight to the pipeline without another archive download. Repeated requests
for a running review share its job. A different review waits for the user to
retry, avoiding competing Stockfish searches and duplicate model charges.

This keeps local setup to one process. The trade-off is that the last 20 jobs
are in memory and disappear on restart. The existing disk caches still apply.
Multiple workers would need shared job storage and concurrency control.
