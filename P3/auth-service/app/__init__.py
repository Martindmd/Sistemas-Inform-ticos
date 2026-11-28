from quart import Quart

app = Quart(__name__)

from . import routes # Debe ir al final, después de crear app (si no, import circular)
