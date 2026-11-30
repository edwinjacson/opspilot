# Classify and escalate a production incident

Owner: Service management. Applies to any incident on customer-facing websites and APIs.

## Severity levels

- Sev 1: customer-facing site down or quotes and payments failing for all users. Page the on-call lead immediately and open a bridge call within 15 minutes.
- Sev 2: a major feature broken or degraded for many users, with a workaround. Notify the on-call lead within 30 minutes.
- Sev 3: minor feature issue or a single user affected. Handle in business hours through the service desk queue.

## First 15 minutes

1. Open an incident in the service desk tool and set the severity.
2. Post in the incident Teams channel with what is affected and when it started.
3. Check the observability dashboards (Splunk and Datadog) for error rate and latency.
4. Check whether a release went out in the last 2 hours; if so, consider rolling back first and investigating after.

## Communications

For Sev 1, send updates every 30 minutes until resolved. Write a post-incident review within 5 working days.
