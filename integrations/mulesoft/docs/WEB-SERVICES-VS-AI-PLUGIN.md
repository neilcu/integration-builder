# Web Services vs Application Integrator (MuleSoft)

**Default:** Control-M for Web Services REST/SOAP per BMC guidance. Provision plugin `Web_Services_REST_plugin` (id RST062023).

**Custom `.ctmai` later if:** packaged multi-step OAuth/poll like IFADF, many flows sharing same token dance.

| IFA pattern | Native Web Services equivalent |
|-------------|----------------------------------|
| OAuth pre-exec | REST connection profile OAuth2 |
| AAF submit/poll | Two jobs + smart folder variables |
| extractInfo | OutputHandling JsonPath |
