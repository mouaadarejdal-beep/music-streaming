"""Point d'entrée Vercel : sert /api/... avec le même gestionnaire que web/server.py."""

import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from web.server import Application, Gestionnaire

Gestionnaire.app = Application()  # une fois par instance


class handler(Gestionnaire):
    def parse_request(self):
        """Rétablit /api/<route> : vercel.json transmet la route dans `_route`."""
        if not super().parse_request():
            return False
        url = urlsplit(self.path)
        params = parse_qsl(url.query, keep_blank_values=True)
        route = next((v for k, v in params if k == "_route"), None)
        if route is not None:
            reste = urlencode([(k, v) for k, v in params if k != "_route"])
            self.path = f"/api/{route}" + (f"?{reste}" if reste else "")
        return True
