
import os
import base64
import hmac

from http.server import ThreadingHTTPServer
from back.server import Handler, init


password = os.environ.get("DEMO_PASSWORD")

if not password:
    raise RuntimeError(
        "Configura DEMO_PASSWORD en Render"
    )

expected = b"Basic " + base64.b64encode(
    f"demo:{password}".encode("utf-8")
)


class RenderHandler(Handler):
    def parse_request(self):
        if not super().parse_request():
            return False

        authorization = self.headers.get(
            "Authorization", ""
        ).encode("utf-8")

        if not hmac.compare_digest(
            authorization, expected
        ):
            self.send_response(401)
            self.send_header(
                "WWW-Authenticate",
                'Basic realm="Delatam Demo"'
            )
            self.send_header("Content-Length", "0")
            self.end_headers()
            self.close_connection = True
            return False

        return True


def main():
    init()

    host = "0.0.0.0"
    port = int(os.environ.get("PORT", "10000"))

    print(
        f"Delatam Render: {host}:{port}",
        flush=True
    )

    ThreadingHTTPServer(
        (host, port),
        RenderHandler
    ).serve_forever()


if __name__ == "__main__":
    main()
