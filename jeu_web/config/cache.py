"""Pages HTML revalidées à chaque visite : après un déploiement, le navigateur ne réaffiche jamais une
ancienne page qui pointerait vers d'anciens CSS/JS (ceux-ci, versionnés, restent en cache)."""
from django.utils.cache import patch_cache_control


class PagesRevalidees:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        reponse = self.get_response(request)
        if reponse.get("Content-Type", "").startswith("text/html") and not reponse.has_header("Cache-Control"):
            patch_cache_control(reponse, no_cache=True, private=True)
        return reponse
