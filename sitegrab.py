import os
import csv
import time
import requests

from urllib.parse import urljoin, urlparse, urldefrag
from bs4 import BeautifulSoup


print("=" * 60)
print("              SITE GRABBER")
print("=" * 60)


URL = input("\nWebsite URL: ").strip()

FOLDER_NAME = input(
    "Output folder name: "
).strip()


print("""
Download options:

1 - Everything
2 - PDFs only
3 - ZIPs only
4 - Documents
5 - Custom extensions
""")


choice = input("Choice: ").strip()


extensions = None

if choice == "2":
    extensions = [".pdf"]

elif choice == "3":
    extensions = [".zip"]

elif choice == "4":
    extensions = [
        ".pdf",
        ".doc",
        ".docx",
        ".xls",
        ".xlsx",
        ".ppt",
        ".pptx",
        ".csv"
    ]

elif choice == "5":
    extensions = [
        "." + x.strip().lower().lstrip(".")
        for x in input(
            "Extensions separated by commas: "
        ).split(",")
        if x.strip()
    ]


try:
    MAX_PAGES = int(
        input(
            "\nMaximum pages (10000 recommended): "
        )
    )

    DELAY = float(
        input(
            "Delay seconds: "
        )
    )

except ValueError:
    print("\nERROR: Enter numbers only.")
    input("\nPress ENTER to close...")
    raise SystemExit


# Always save beside this script.
SCRIPT_FOLDER = os.path.dirname(
    os.path.abspath(__file__)
)

# Prevent accidental absolute/system paths.
for char in [
    "/",
    "\\",
    ":",
    "*",
    "?",
    '"',
    "<",
    ">",
    "|"
]:
    FOLDER_NAME = FOLDER_NAME.replace(
        char,
        "_"
    )

FOLDER = os.path.join(
    SCRIPT_FOLDER,
    FOLDER_NAME
)


try:
    os.makedirs(
        FOLDER,
        exist_ok=True
    )

except PermissionError:
    print(
        "\nERROR: Windows denied access to:",
        FOLDER
    )

    input(
        "\nPress ENTER to close..."
    )

    raise SystemExit


CSV_FILE = os.path.join(
    FOLDER,
    "index.csv"
)


with open(
    CSV_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as f:

    writer = csv.writer(f)

    writer.writerow(
        [
            "status",
            "url",
            "file"
        ]
    )


def log(status, url, file=""):

    with open(
        CSV_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as f:

        csv.writer(f).writerow(
            [
                status,
                url,
                file
            ]
        )


def clean(url):

    return urldefrag(url)[0]


def same_domain(url):

    return (
        urlparse(url).netloc
        ==
        urlparse(URL).netloc
    )


def filename(url):

    parsed = urlparse(url)

    name = os.path.basename(
        parsed.path
    )

    if not name:
        name = "index.html"

    if parsed.query:
        name = (
            name
            + "_"
            + parsed.query
        )

    for char in [
        "/",
        "\\",
        "?",
        "&",
        "=",
        ":",
        "*",
        '"',
        "<",
        ">",
        "|"
    ]:
        name = name.replace(
            char,
            "_"
        )

    return name[-180:]


def should_download(url):

    if extensions is None:
        return True

    lower = url.lower()

    return any(
        lower.endswith(ext)
        or ext in lower
        for ext in extensions
    )


def download(url, response=None):

    try:

        file = os.path.join(
            FOLDER,
            filename(url)
        )

        if os.path.exists(file):
            print(
                "SKIP:",
                os.path.basename(file)
            )

            log(
                "SKIPPED",
                url,
                file
            )

            return

        if response is None:
            response = requests.get(
                url,
                timeout=30,
                allow_redirects=True,
                headers={
                    "User-Agent":
                    "Mozilla/5.0"
                }
            )

        if response.status_code != 200:
            print(
                "FAILED:",
                response.status_code,
                url
            )

            log(
                "FAILED",
                url,
                ""
            )

            return

        with open(
            file,
            "wb"
        ) as f:

            f.write(
                response.content
            )

        print(
            "DOWNLOADED:",
            os.path.basename(file)
        )

        log(
            "DOWNLOADED",
            url,
            file
        )

    except Exception as e:

        print(
            "Download error:",
            e
        )

        log(
            "ERROR",
            url,
            str(e)
        )


queue = [
    clean(URL)
]

visited = set()


print("\nStarting...\n")
print("Saving to:", FOLDER)
print()


try:

    while queue and len(visited) < MAX_PAGES:

        current = clean(
            queue.pop(0)
        )

        if current in visited:
            continue

        visited.add(
            current
        )

        print(
            f"{len(visited)}/{MAX_PAGES}",
            current
        )

        try:

            r = requests.get(
                current,
                timeout=30,
                allow_redirects=True,
                headers={
                    "User-Agent":
                    "Mozilla/5.0"
                }
            )

        except Exception as e:

            print(
                "Request error:",
                e
            )

            log(
                "ERROR",
                current,
                str(e)
            )

            time.sleep(
                DELAY
            )

            continue


        if r.status_code != 200:

            print(
                "FAILED:",
                r.status_code
            )

            log(
                "FAILED",
                current,
                ""
            )

            time.sleep(
                DELAY
            )

            continue


        if should_download(current):

            download(
                current,
                r
            )


        content_type = r.headers.get(
            "Content-Type",
            ""
        ).lower()


        if "text/html" in content_type:

            soup = BeautifulSoup(
                r.text,
                "lxml"
            )

            for a in soup.find_all(
                "a",
                href=True
            ):

                link = clean(
                    urljoin(
                        current,
                        a["href"]
                    )
                )

                if (
                    link.startswith(
                        ("http://", "https://")
                    )
                    and same_domain(link)
                    and link not in visited
                    and link not in queue
                ):

                    queue.append(
                        link
                    )


        time.sleep(
            DELAY
        )


except KeyboardInterrupt:

    print(
        "\nStopped manually."
    )


print("\nDONE")

print(
    "Visited:",
    len(visited)
)

print(
    "Folder:",
    FOLDER
)

input(
    "\nPress ENTER to close..."
)