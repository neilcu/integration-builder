# MuleSoft use-case discovery

## Patterns

- **A Scheduled trigger:** CTM after upstream work completes → POST Mule listener/API.
- **B Async + poll:** POST returns id → GET poll until SUCCESS/FAILED.
- **C Lifecycle:** CloudHub/RTF start-stop via Anypoint Management API.
- **D Reverse:** Mule calls Control-M Automation API for downstream batch.
- **E SOAP:** Job:Web Services SOAP when WSDL exists.

## Questions for customer

1. Business schedule (nightly, file-trigger, month-end chain)?
2. App/API name and Anypoint environment?
3. REST, SOAP, or both (OpenAPI/RAML link)?
4. Sync or async with status URL?
5. Auth (Connected App, API key)?
6. Runtime duration → one job vs poll chain?
7. CTM variables needed from response (JsonPath)?

Until known: implement Pattern A stub + Pattern B poll skeleton in `examples/`.
