"""The browser's performance timeline of the page under test (#180, #185).

W3C Performance Timeline: the page's navigation and every resource it
fetched, with duration and HTTP status. A blank SPA shell alone cannot tell a
slow or failed bundle from a script error; this can (a blocked bundle leaves a
responseStatus of 0).

Both test layers keep it on failure: the integration driver fixture saves it
to <test>.timing.json, the Behave hooks attach it to the Allure result. Hence
this module lives in core, which both layers import, and not in tests/helpers,
which pulls in pytest (as core/page_errors.py, #183).
"""

TIMING_SCRIPT = """
return JSON.stringify({
  readyState: document.readyState,
  entries: performance.getEntries().map((entry) => entry.toJSON()),
}, null, 2);
"""
