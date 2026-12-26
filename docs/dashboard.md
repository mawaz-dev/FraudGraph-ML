# Dashboard guide

1. Start the local Python server with python -m fraudgraph.web.
2. Open the printed loopback URL. The read-only API supplies a fixed seeded set of synthetic held-out cases.
3. Review the metric cards, search by case/account ID, and toggle flagged-only.
4. Select an item to view its score, directed current/prior edges and exact logit contributions.
5. Press Ctrl+C to stop the server.

The browser builds DOM text with textContent, uses allowlisted static routes and a restrictive content security policy. It does not accept uploads, connect to payment systems, or implement real authentication or production deployment. The included browser demo exercises actual filtering, selection, empty-state recovery and captures the running interface. Browser CI stores PNG and WebM as workflow artifacts.
