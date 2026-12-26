"""Languages of the pages written for Banzai Chess, and the texts of the error pages."""

from typing import Any

from aiohttp import web
from aiohttp_session import get_session

# English is the default and has no suffix
SITE_LANGS = ("it", "es", "fr", "de", "pt")


def site_doc(name: str, context: Any) -> str:
    lang = context["lang"]
    return f"docs/{name}.{lang}.html" if lang in SITE_LANGS else f"docs/{name}.html"


_PAGE_TEXTS = {
    "Page not found.": ("Pagina non trovata.", "Página no encontrada.", "Page introuvable.", "Seite nicht gefunden.", "Página não encontrada."),
    "Return to Banzai Chess": ("Torna a Banzai Chess", "Volver a Banzai Chess", "Retour à Banzai Chess", "Zurück zu Banzai Chess", "Voltar ao Banzai Chess"),
    "Reset Banzai Chess browser data": ("Ripristina i dati di Banzai Chess nel browser", "Restablecer los datos de Banzai Chess en el navegador", "Réinitialiser les données de Banzai Chess dans le navigateur", "Browserdaten von Banzai Chess zurücksetzen", "Redefinir os dados do Banzai Chess no navegador"),
    "Use this when Banzai Chess does not load correctly after an update, or when the page remains blank or black.": ("Usa questa funzione se Banzai Chess non si carica correttamente dopo un aggiornamento, o se la pagina resta bianca o nera.", "Úsalo si Banzai Chess no carga bien tras una actualización, o si la página se queda en blanco o en negro.", "Utilisez ceci si Banzai Chess ne se charge pas correctement après une mise à jour, ou si la page reste blanche ou noire.", "Nutze dies, wenn Banzai Chess nach einem Update nicht richtig lädt oder die Seite weiß oder schwarz bleibt.", "Use isto se o Banzai Chess não carregar corretamente após uma atualização, ou se a página ficar branca ou preta."),
    "This clears cached Banzai Chess files and browser storage for this site. Your login cookie is not cleared, so you should stay signed in.": ("Vengono cancellati i file in cache di Banzai Chess e la memoria del browser per questo sito. Il cookie di accesso resta, quindi dovresti rimanere connesso.", "Se borran los archivos en caché de Banzai Chess y el almacenamiento del navegador de este sitio. La cookie de acceso se conserva, así que deberías seguir conectado.", "Les fichiers en cache de Banzai Chess et le stockage du navigateur pour ce site sont effacés. Le cookie de connexion est conservé : vous devriez rester connecté.", "Zwischengespeicherte Dateien von Banzai Chess und der Browserspeicher dieser Website werden gelöscht. Das Anmelde-Cookie bleibt, du solltest also angemeldet bleiben.", "São apagados os arquivos em cache do Banzai Chess e o armazenamento do navegador deste site. O cookie de acesso é mantido, por isso deve continuar conectado."),
    "Locally saved preferences, such as board and piece settings, may return to their defaults.": ("Le preferenze salvate nel browser, come scacchiera e pezzi, potrebbero tornare ai valori iniziali.", "Las preferencias guardadas localmente, como tablero y piezas, pueden volver a los valores iniciales.", "Les préférences enregistrées localement, comme l’échiquier et les pièces, peuvent revenir aux valeurs par défaut.", "Lokal gespeicherte Einstellungen, etwa für Brett und Figuren, können auf die Standardwerte zurückgesetzt werden.", "As preferências guardadas localmente, como tabuleiro e peças, podem voltar aos valores iniciais."),
    "Reset Banzai Chess": ("Ripristina Banzai Chess", "Restablecer Banzai Chess", "Réinitialiser Banzai Chess", "Banzai Chess zurücksetzen", "Redefinir Banzai Chess"),
    "Cancel": ("Annulla", "Cancelar", "Annuler", "Abbrechen", "Cancelar"),
    "Banzai Chess reset complete": ("Ripristino di Banzai Chess completato", "Banzai Chess restablecido", "Réinitialisation de Banzai Chess terminée", "Banzai Chess wurde zurückgesetzt", "Redefinição do Banzai Chess concluída"),
    "Reset complete": ("Ripristino completato", "Restablecimiento completado", "Réinitialisation terminée", "Zurücksetzen abgeschlossen", "Redefinição concluída"),
    "Cached Banzai Chess files and browser storage were cleared. Your login cookie was preserved.": ("I file in cache di Banzai Chess e la memoria del browser sono stati cancellati. Il cookie di accesso è stato conservato.", "Se borraron los archivos en caché de Banzai Chess y el almacenamiento del navegador. La cookie de acceso se conservó.", "Les fichiers en cache de Banzai Chess et le stockage du navigateur ont été effacés. Le cookie de connexion a été conservé.", "Die zwischengespeicherten Dateien von Banzai Chess und der Browserspeicher wurden gelöscht. Das Anmelde-Cookie blieb erhalten.", "Os arquivos em cache do Banzai Chess e o armazenamento do navegador foram apagados. O cookie de acesso foi mantido."),
    "Open Banzai Chess again to download a fresh copy of the site.": ("Riapri Banzai Chess per scaricare una copia aggiornata del sito.", "Vuelve a abrir Banzai Chess para descargar una copia nueva del sitio.", "Rouvrez Banzai Chess pour télécharger une copie à jour du site.", "Öffne Banzai Chess erneut, um eine frische Kopie der Website zu laden.", "Abra novamente o Banzai Chess para baixar uma cópia atualizada do site."),
}


async def request_language(request: web.Request) -> str:
    """For pages served outside the normal views: saved choice, else the browser's language."""
    try:
        lang = (await get_session(request)).get("lang")
    except Exception:  # error pages must render even without a usable session
        lang = None
    lang = (lang or request.headers.get("Accept-Language", ""))[:2]
    return lang if lang in SITE_LANGS else "en"


def translate_page(html: str, lang: str) -> str:
    if lang not in SITE_LANGS:
        return html
    i = SITE_LANGS.index(lang)
    head, sep, body = html.partition("</style>")
    # one line, so that sentences wrapped in the HTML source still match
    body = " ".join(body.split())
    for english in sorted(_PAGE_TEXTS, key=len, reverse=True):
        translated = _PAGE_TEXTS[english][i]
        body = body.replace(english, translated)
        head = head.replace(f"<title>{english}</title>", f"<title>{translated}</title>")
    return (head + sep + body).replace('<html lang="en"', f'<html lang="{lang}"')
