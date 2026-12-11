
"""Research references for lessons without requiring Gemini.

All entries are discovered from external sources. If a provider fails,
report that failure rather than inventing a citation.
Books are metadata/available summaries, not claims that the full book
has been read.
"""

import json
import re
from urllib.parse import parse_qs, urlparse

import requests
from bs4 import BeautifulSoup
from ddgs import DDGS

USER_AGENT = "Mozilla/5.0 (compatible; LessonCreatorResearch/1.1)"
HEADERS = {"User-Agent": USER_AGENT}


def _plain_text(value):
    return " ".join(
        BeautifulSoup(str(value or ""), "html.parser")
        .get_text(" ", strip=True)
        .split()
    )


def _valid_url(url):
    parsed = urlparse(str(url or ""))
    return parsed.scheme in {"http", "https"} and bool(parsed.hostname)


def _read_page(url):
    """Read public HTML if available."""
    if not _valid_url(url):
        return ""

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=7
        )
        response.raise_for_status()

        if "text/html" not in response.headers.get(
            "Content-Type", ""
        ).lower():
            return ""

        soup = BeautifulSoup(
            response.text[:350000],
            "html.parser"
        )

        for element in soup([
            "script", "style", "nav",
            "footer", "header", "aside"
        ]):
            element.decompose()

        main = (
            soup.find("article")
            or soup.find("main")
            or soup.body
            or soup
        )

        return " ".join(
            main.get_text(" ", strip=True).split()
        )[:6500]

    except requests.RequestException:
        return ""


def _search_websites(query):
    websites = []
    seen = set()

    with DDGS(timeout=12) as engine:
        hits = engine.text(query, max_results=7)

    for hit in hits or []:
        url = hit.get("href") or hit.get("url") or ""

        if not _valid_url(url) or url in seen:
            continue

        seen.add(url)

        websites.append({
            "title": hit.get("title") or "Untitled website",
            "url": url,
            "description": _plain_text(
                hit.get("body")
            )[:750],
            "content": _read_page(url)
        })

        if len(websites) >= 5:
            break

    return websites


def _open_library_books(topic):
    response = requests.get(
        "https://openlibrary.org/search.json",
        params={
            "q": topic,
            "fields": (
                "key,title,author_name,"
                "first_publish_year,first_sentence,subject"
            ),
            "limit": 8
        },
        headers=HEADERS,
        timeout=12
    )

    response.raise_for_status()

    books = []

    terms = {
        word.lower()
        for word in re.findall(
            r"[A-Za-z0-9+#.]+", topic
        )
        if len(word) > 3
    }

    
    for doc in response.json().get("docs", []):
        key = str(doc.get("key") or "").strip()

        if re.fullmatch(r"OL\d+W", key):
            key = "/works/" + key

        if not key.startswith("/works/"):
            continue


        title = doc.get("title") or ""
        authors = doc.get("author_name") or []
        subjects = doc.get("subject") or []
        sentence = doc.get("first_sentence") or ""

        if isinstance(sentence, list):
            sentence = " ".join(
                str(s) for s in sentence[:2]
            )

        relevance = (
            f"{title} "
            f"{' '.join(str(s) for s in subjects[:12])} "
            f"{sentence}"
        ).lower()

        if terms and not any(
            term in relevance for term in terms
        ):
            continue

        books.append({
            "title": title,
            "authors": authors[:5],
            "url": "https://openlibrary.org" + key,
            "description": _plain_text(sentence)[:1100],
            "published_date": str(
                doc.get("first_publish_year") or ""
            ),
            "source": "Open Library"
        })

        if len(books) == 4:
            break

    return books


def _google_books(topic):
    response = requests.get(
        "https://www.googleapis.com/books/v1/volumes",
        params={
            "q": topic,
            "maxResults": 6,
            "printType": "books"
        },
        headers=HEADERS,
        timeout=12
    )

    response.raise_for_status()

    books = []

    for volume in response.json().get("items", []):
        info = volume.get("volumeInfo", {})

        url = (
            info.get("infoLink")
            or info.get("previewLink")
        )

        if not _valid_url(url):
            continue

        books.append({
            "title": info.get("title") or "Untitled book",
            "authors": info.get("authors") or [],
            "url": url,
            "description": _plain_text(
                info.get("description")
            )[:1100],
            "published_date": str(
                info.get("publishedDate") or ""
            ),
            "source": "Google Books"
        })

        if len(books) == 4:
            break

    return books


def _search_books(topic, errors):
    """Try Open Library, then Google Books."""

    failures = []

    for provider in (
        _open_library_books,
        _google_books
    ):
        try:
            items = provider(topic)

            if items:
                return items

            failures.append(
                f"{provider.__name__}: no relevant results"
            )

        except requests.RequestException as exc:
            response = getattr(exc, "response", None)
            status = getattr(
                response, "status_code", None
            )

            if status:
                failures.append(
                    f"{provider.__name__}: HTTP {status}"
                )
            else:
                failures.append(
                    f"{provider.__name__}: "
                    f"{type(exc).__name__}"
                )

        except (ValueError, TypeError, KeyError) as exc:
            failures.append(
                f"{provider.__name__}: "
                f"{type(exc).__name__}"
            )

    errors.append(
        "Book research unavailable ("
        + "; ".join(failures)
        + ")"
    )

    return []


def _parse_youtube_url(url):
    if not _valid_url(url):
        return None

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()

    video_id = ""

    if (
        host in {
            "youtube.com",
            "www.youtube.com",
            "m.youtube.com"
        }
        and parsed.path == "/watch"
    ):
        video_id = parse_qs(
            parsed.query
        ).get("v", [""])[0]

    elif host in {
        "youtu.be",
        "www.youtu.be"
    }:
        video_id = (
            parsed.path.strip("/").split("/")[0]
        )

    if re.fullmatch(
        r"[A-Za-z0-9_-]{11}", video_id
    ):
        return (
            "https://www.youtube.com/watch?v="
            + video_id
        )

    return None


def _youtube_direct(query):
    """Search YouTube's public search page."""

    response = requests.get(
        "https://www.youtube.com/results",
        params={"search_query": query},
        headers={
            **HEADERS,
            "Accept-Language": "en-US,en;q=0.9"
        },
        timeout=12
    )

    response.raise_for_status()

    html = response.text
    videos = []
    seen = set()

    decoder = json.JSONDecoder()

    for match in re.finditer(
        r'"videoRenderer"\s*:\s*',
        html
    ):
        try:
            data, _ = decoder.raw_decode(
                html[match.end():]
            )

        except (ValueError, TypeError):
            continue

        video_id = data.get("videoId", "")

        url = _parse_youtube_url(
            "https://www.youtube.com/watch?v="
            + video_id
        )

        if not url or url in seen:
            continue

        title_runs = (
            (data.get("title") or {}).get("runs")
            or []
        )

        title = " ".join(
            str(part.get("text", ""))
            for part in title_runs
        ).strip()

        if not title:
            continue

        seen.add(url)

        videos.append({
            "title": title,
            "url": url,
            "description": "",
            "source": "YouTube"
        })

        if len(videos) >= 4:
            break

    return videos


def _youtube_from_web_search(query):
    """Fallback using website search."""

    videos = []
    seen = set()

    with DDGS(timeout=12) as engine:
        hits = engine.text(
            f"{query} site:youtube.com/watch",
            max_results=15
        )

    for hit in hits or []:
        url = _parse_youtube_url(
            hit.get("href")
            or hit.get("url")
            or ""
        )

        if not url or url in seen:
            continue

        seen.add(url)

        videos.append({
            "title": (
                hit.get("title")
                or "YouTube video"
            ),
            "url": url,
            "description": _plain_text(
                hit.get("body")
            )[:600],
            "source": "YouTube"
        })

        if len(videos) == 4:
            break

    return videos


def _search_videos(topic, errors):
    """Try YouTube directly, then a search fallback."""

    failures = []

    for provider in (
        _youtube_direct,
        _youtube_from_web_search
    ):
        try:
            items = provider(
                f"{topic} tutorial"
            )

            if items:
                return items

            failures.append(
                f"{provider.__name__}: no video results"
            )

        except requests.RequestException as exc:
            response = getattr(exc, "response", None)
            status = getattr(
                response, "status_code", None
            )

            if status:
                failures.append(
                    f"{provider.__name__}: HTTP {status}"
                )
            else:
                failures.append(
                    f"{provider.__name__}: "
                    f"{type(exc).__name__}"
                )

        except Exception as exc:
            failures.append(
                f"{provider.__name__}: "
                f"{type(exc).__name__}"
            )

    errors.append(
        "YouTube research unavailable ("
        + "; ".join(failures)
        + ")"
    )

    return videos if False else []


def research_lesson(title, objective):
    """Collect sources for a lesson."""

    title = str(title or "").strip()
    objective = str(objective or "").strip()

    if not title or not objective:
        raise ValueError(
            "Lesson title and learning objective are required."
        )

    result = {
        "websites": [],
        "books": [],
        "videos": [],
        "errors": []
    }

    try:
        result["websites"] = _search_websites(
            f"{title} {objective[:100]}"
        )

        if not result["websites"]:
            result["errors"].append(
                "Website research returned no results."
            )

    except Exception as exc:
        result["errors"].append(
            "Website research unavailable: "
            + type(exc).__name__
        )

    
    book_errors = []
    result["books"] = _search_books(title, book_errors)

    if not result["books"]:
        keywords = [
            word for word in title.split()
            if word.lower() not in {
                "introduction", "to", "of", "and",
                "the", "basics", "a", "an"
            }
        ]

        if keywords:
            result["books"] = _search_books(
                keywords[0], []
            )

    if not result["books"]:
        result["errors"].extend(book_errors)


    result["videos"] = _search_videos(
        title,
        result["errors"]
    )

    if not (
        result["websites"]
        or result["books"]
        or result["videos"]
    ):
        raise RuntimeError(
            "Research could not retrieve any sources. "
            "Please retry."
        )

    return result
