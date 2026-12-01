# Control-M to MuleSoft (Anypoint)

MuleSoft is usually integrated with **Control-M for Web Services REST** and/or **Web Services SOAP** (native job types), not a custom Application Integrator `.ctmai`, unless the customer needs packaged multi-step OAuth polling like IFADF/IFDBX.

## When to use which mechanism

| Need | Mechanism |
|------|-----------|
| Single HTTP/SOAP call to trigger or query Mule | **Job:Web Services REST** or **Job:Web Services SOAP** |
| OAuth2 / client credentials | Web Services REST connection profile |
| POST trigger + poll with variables | Multiple REST jobs + **OutputHandling** JsonPath |
| Complex packaged poll/retry for EM | Optional future `MULE.ctmai` (IFA clone) |

## Docs

- [Use-case discovery](docs/USE-CASE-DISCOVERY.md)
- [Web Services vs AI plugin](docs/WEB-SERVICES-VS-AI-PLUGIN.md)

## Customer inputs

1. CloudHub / RTF / hybrid and base URLs
2. Trigger: HTTP listener, API Manager endpoint, or Management API
3. Auth: Connected App, API key, or basic
4. Sync vs async and status API
5. SOAP if legacy bridges exist
