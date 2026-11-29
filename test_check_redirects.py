"""Run: python test_check_redirects.py  (starts a small local server, no internet needed)"""
import http.server
import threading

import check_redirects as c

ROUTES = {
    "/old-ok": (301, "/products/new-ok"),
    "/products/new-ok": (200, None),
    "/old-chain": (301, "/mid"),
    "/mid": (301, "/products/new-ok"),
    "/old-302": (302, "/products/new-ok"),
    "/old-home": (301, "/"),
    "/": (200, None),
    "/old-wrong": (301, "/collections/other"),
    "/collections/other": (200, None),
    "/old-live": (200, None),
    "/old-broken": (301, "/products/gone"),
}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        status, loc = ROUTES.get(self.path, (404, None))
        self.send_response(status)
        if loc:
            self.send_header("Location", loc)
        self.end_headers()

    def log_message(self, *a):
        pass


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    site = "http://127.0.0.1:%d" % srv.server_address[1]
    rows = [
        ("/old-ok", "/products/new-ok"),
        ("/old-chain", "/products/new-ok"),
        ("/old-302", "/products/new-ok"),
        ("/old-home", "/products/new-ok"),
        ("/old-wrong", "/products/new-ok"),
        ("/old-live", "/products/new-ok"),
        ("/old-missing", "/products/new-ok"),
        ("/old-broken", "/products/gone"),
        ("/OLD-OK/", site + "/products/new-ok/"),
    ]
    got = {r["src"]: r for r in c.run(rows, site, workers=3, timeout=5)}
    expect = {
        "/old-ok": "OK", "/old-chain": "WARN", "/old-302": "WARN", "/old-home": "FAIL",
        "/old-wrong": "FAIL", "/old-live": "FAIL", "/old-missing": "FAIL", "/old-broken": "FAIL",
    }
    for src, verdict in expect.items():
        assert got[src]["verdict"] == verdict, (src, got[src])
    assert got["/old-home"]["note"] == "goes to the home page"
    assert "still exists" in got["/old-live"]["note"]
    assert got["/old-broken"]["note"] == "ends on 404"
    assert got["/OLD-OK/"]["verdict"] == "FAIL"  # path is case-sensitive on the test server -> 404
    srv.shutdown()
    print("All tests passed")


if __name__ == "__main__":
    main()
